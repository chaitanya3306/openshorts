import pytest
from pathlib import Path
from reframe_v2 import (
    DELIVERY_MIN_WIDTH,
    concat_list_content,
    dedupe_sendcmd_lines,
    delivery_size,
    general_filtergraph,
    scene_frame_ranges,
    source_already_fits,
)

VERTICAL = 9 / 16


def test_sendcmd_lines_dedupe_to_change_points():
    xs = [100, 100, 100, 104, 104, 110]
    lines = dedupe_sendcmd_lines(xs, fps=30.0)
    assert lines == [
        "0.0000 crop@c x 100;",
        "0.1000 crop@c x 104;",
        "0.1667 crop@c x 110;",
    ]


def test_sendcmd_static_camera_is_single_command():
    assert len(dedupe_sendcmd_lines([250] * 300, fps=30.0)) == 1


def test_scene_ranges_clamped_and_keep_strategy():
    ranges = scene_frame_ranges(
        [(0, 100), (100, 250), (250, 400)],
        ['TRACK', 'GENERAL', 'TRACK'],
        total_frames=200,
    )
    # Third scene starts past the decoded frame count -> dropped, and the
    # GENERAL strategy stays attached to its own range.
    assert ranges == [(0, 100, 'TRACK'), (100, 200, 'GENERAL')]


def test_scene_ranges_missing_strategy_defaults_to_track():
    assert scene_frame_ranges([(0, 10)], [], 10) == [(0, 10, 'TRACK')]


def test_concat_list_format():
    content = concat_list_content(["/tmp/a/seg_000.mp4", "/tmp/a/seg_001.mp4"])
    assert content == "file '/tmp/a/seg_000.mp4'\nfile '/tmp/a/seg_001.mp4'\n"


class TestDeliverySize:
    """A 720p source must not produce a 406x720 clip (prod audit, 25-jul-2026)."""

    def test_720p_source_is_upscaled_to_the_delivery_floor(self):
        assert delivery_size(1280, 720, VERTICAL) == (1080, 1920)

    def test_1080p_source_lands_on_the_floor_exactly(self):
        assert delivery_size(1920, 1080, VERTICAL) == (1080, 1920)

    def test_tiny_source_still_reaches_the_floor(self):
        # 360x640 sources were shipping as-is; platforms treat that as junk.
        assert delivery_size(640, 360, VERTICAL) == (1080, 1920)

    def test_high_res_source_is_never_downscaled(self):
        # 4K source: the native crop is already well past the floor, so keep it.
        assert delivery_size(3840, 2160, VERTICAL) == (1216, 2160)

    def test_already_vertical_source_keeps_its_full_height(self):
        assert delivery_size(1080, 1920, VERTICAL) == (1080, 1920)

    def test_square_output_uses_the_same_floor(self):
        assert delivery_size(1280, 720, 1.0) == (1080, 1080)

    def test_dimensions_are_always_even(self):
        for w, h in [(1280, 720), (1920, 1080), (854, 480), (3840, 2160), (641, 361)]:
            out_w, out_h = delivery_size(w, h, VERTICAL)
            assert out_w % 2 == 0 and out_h % 2 == 0, (w, h)

    def test_never_returns_below_the_floor(self):
        for w, h in [(320, 180), (640, 360), (1280, 720), (1920, 1080)]:
            assert delivery_size(w, h, VERTICAL)[0] >= DELIVERY_MIN_WIDTH

    def test_aspect_ratio_is_preserved(self):
        for w, h in [(1280, 720), (640, 360), (3840, 2160)]:
            out_w, out_h = delivery_size(w, h, VERTICAL)
            assert abs(out_w / out_h - VERTICAL) < 0.01, (w, h)


def test_general_filtergraph_targets_output_geometry():
    graph = general_filtergraph(1080, 1920)
    assert "gblur" in graph
    assert "overlay=x=(W-w)/2:y=(H-h)/2" in graph


class TestGeneralLayout:
    """GENERAL used to leave the content at 32% of the frame, floating in blur."""

    def test_content_is_scaled_by_height_not_width(self):
        from reframe_v2 import GENERAL_CONTENT_HEIGHT_RATIO
        graph = general_filtergraph(1080, 1920)
        expected = int(1920 * GENERAL_CONTENT_HEIGHT_RATIO)
        expected += expected % 2
        assert f"scale=-2:{expected}" in graph

    def test_content_height_is_even(self):
        # Odd dimensions are rejected by the encoder. Read the FOREGROUND
        # scale — the background line also contains a scale=-2: term.
        for out_h in (1920, 1080, 1078, 976):
            graph = general_filtergraph(1080, out_h)
            fg = graph.split("[fga]scale=-2:")[1]
            h = int(fg.split(",")[0])
            assert h % 2 == 0, (out_h, h)

    def test_overflow_is_trimmed_never_padded(self):
        # min() keeps it a no-op for sources narrower than the frame.
        graph = general_filtergraph(1080, 1920)
        assert "crop=w=min(iw\\,1080):h=ih" in graph

    def test_content_fills_more_than_the_old_full_width_fit(self):
        # A 16:9 source fitted to full width was 9/16 of it — 0.5625 * 1080
        # = 608px, i.e. 32% of a 1920 frame. The new layout must beat that.
        from reframe_v2 import GENERAL_CONTENT_HEIGHT_RATIO
        old_ratio = (1080 * 9 / 16) / 1920
        assert GENERAL_CONTENT_HEIGHT_RATIO > old_ratio

    def test_keeps_most_of_the_source_width(self):
        # GENERAL is for groups and landscapes: cropping the sides too hard
        # cuts people out of frame, which is the whole thing it exists to avoid.
        from reframe_v2 import GENERAL_CONTENT_HEIGHT_RATIO
        scaled_w = 1920 * GENERAL_CONTENT_HEIGHT_RATIO * (16 / 9)
        assert 1080 / scaled_w > 0.70, "keeps less than 70% of the source width"


class TestVerticalSource:
    """An already-vertical upload used to come back shrunk into a blurred bed.

    The scene classifier sends face-less shots (a slide, a screen recording) to
    GENERAL, and GENERAL scaled the content to 42% of the frame height — on a
    9:16 source that is 453px of 1080, floating over a blurred copy of itself.
    """

    def test_vertical_source_needs_no_reframe(self):
        assert source_already_fits(1080, 1920, VERTICAL)
        assert source_already_fits(720, 1280, VERTICAL)
        assert source_already_fits(1080, 2400, VERTICAL)  # taller than 9:16

    def test_landscape_and_squarish_sources_still_reframe(self):
        assert not source_already_fits(1920, 1080, VERTICAL)
        assert not source_already_fits(1080, 1080, VERTICAL)
        assert not source_already_fits(1080, 1350, VERTICAL)  # 4:5 has width to cut

    def test_general_never_renders_the_source_narrower_than_the_frame(self):
        # 1080x1920 in a 1080x1920 frame: the foreground must fill it, not sit
        # at 0.42 * 1920 = 806 (453px wide).
        graph = general_filtergraph(1080, 1920, orig_w=1080, orig_h=1920)
        assert "[fga]scale=-2:1920," in graph

    def test_portrait_source_fills_the_width(self):
        # 4:5 source: full width is reached at 1350, well above the 806 default.
        graph = general_filtergraph(1080, 1920, orig_w=1080, orig_h=1350)
        assert "[fga]scale=-2:1350," in graph

    def test_landscape_keeps_the_presence_ratio(self):
        # The floor must not disturb the case the ratio was tuned for: a 16:9
        # source fills the width at 608, below the 806 the ratio asks for.
        from reframe_v2 import GENERAL_CONTENT_HEIGHT_RATIO
        expected = int(1920 * GENERAL_CONTENT_HEIGHT_RATIO)
        expected += expected % 2
        graph = general_filtergraph(1080, 1920, orig_w=1920, orig_h=1080)
        assert f"[fga]scale=-2:{expected}," in graph

    def test_floor_keeps_the_height_even(self):
        for orig_h in (1919, 1351, 1233):
            graph = general_filtergraph(1080, 1920, orig_w=1080, orig_h=orig_h)
            h = int(graph.split("[fga]scale=-2:")[1].split(",")[0])
            assert h % 2 == 0, (orig_h, h)


class TestPersistRenderDecisions:
    """Tests for PERSIST_RENDER_DECISIONS env flag."""

    def test_panel_geometry_info_includes_upscale(self):
        """Test that panel_geometry_info returns upscale_factor."""
        from panel_layout import panel_geometry_info

        centres = [(0.2, 0.5), (0.5, 0.5), (0.8, 0.5)]

        info = panel_geometry_info(1920, 1080, 540, 960, centres)

        assert len(info) == 3
        for person in info:
            assert "centre" in person
            assert "neighbour_gap" in person
            assert "tightness" in person
            assert "crop_w" in person
            assert "crop_h" in person
            assert "crop_x" in person
            assert "crop_y" in person
            assert "upscale_factor" in person
            assert isinstance(person["upscale_factor"], float)
            assert person["upscale_factor"] > 0

    def test_scene_decision_records_built_for_all_strategies(self, tmp_path, monkeypatch):
        """Integration test: render() builds scene_decision for each layout type.

        This tests the real code path in reframe_v2.render() that builds
        scene_decision dicts. We use a minimal synthetic video and monkeypatch
        the heavy deps (scene detection, face detection, etc.) to exercise the
        decision-building logic for TRACK, GENERAL, SPLIT, PANEL, WIDE, INSET,
        SCREENCAST strategies.

        Skipped on Windows because main.py imports yt_account which needs fcntl
        (Unix-only). The real code path is validated on Linux in CI.
        """
        pytest.importorskip("fcntl")  # skip on Windows

        import os
        import json
        import cv2
        import numpy as np
        from unittest.mock import patch

        # Create a tiny synthetic video (60 frames, 1280x720, 30fps = 2s)
        video_path = str(tmp_path / "test_input.mp4")
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(video_path, fourcc, 30.0, (1280, 720))
        for _ in range(60):
            frame = np.zeros((720, 1280, 3), dtype=np.uint8)
            out.write(frame)
        out.release()

        # Monkeypatch the heavy external dependencies using patch.multiple
        # to avoid Python's nested with-block limit
        import main as m
        import split_layout
        import panel_layout
        import screencast_layout
        import camera_inset
        import reframe_v2
        import punch_in
        import active_speaker

        patches = {
            'detect_scenes': patch.object(m, 'detect_scenes', return_value=(
                [(m.FrameTimecode(0, 30), m.FrameTimecode(10, 30)),
                 (m.FrameTimecode(10, 30), m.FrameTimecode(20, 30)),
                 (m.FrameTimecode(20, 30), m.FrameTimecode(30, 30)),
                 (m.FrameTimecode(30, 30), m.FrameTimecode(40, 30)),
                 (m.FrameTimecode(40, 30), m.FrameTimecode(50, 30)),
                 (m.FrameTimecode(50, 30), m.FrameTimecode(60, 30))],
                30.0
            )),
            'get_video_resolution': patch.object(m, 'get_video_resolution', return_value=(1280, 720)),
            'analyze_scenes_strategy': patch.object(m, 'analyze_scenes_strategy', return_value=[
                'TRACK', 'GENERAL', 'SPLIT', 'PANEL', 'WIDE', 'INSET'
            ]),
            'detect_split_scenes': patch.object(split_layout, 'detect_split_scenes', return_value={
                2: [(0.3, 0.5), (0.7, 0.5)]
            }),
            'detect_panel_scenes': patch.object(panel_layout, 'detect_panel_scenes', return_value={
                3: [(0.2, 0.5), (0.5, 0.5), (0.8, 0.5)]
            }),
            'detect_screencast_scenes': patch.object(screencast_layout, 'detect_screencast_scenes', return_value={
                4: ('WIDE', None)
            }),
            'camera_inset_detect': patch.object(camera_inset, 'detect', return_value=(0.1, 0.1, 0.3, 0.3)),
            'camera_inset_present': patch.object(camera_inset, 'present_in_scene', return_value=True),
            'camera_inset_detect_in_scene': patch.object(camera_inset, 'detect_in_scene', return_value=(0.1, 0.1, 0.3, 0.3)),
            'camera_inset_filtergraph': patch.object(camera_inset, 'inset_filtergraph', return_value="test_graph"),
            'screencast_filtergraph': patch.object(screencast_layout, 'screencast_filtergraph', return_value="test_graph"),
            'focus_filtergraph': patch.object(screencast_layout, 'focus_filtergraph', return_value="test_graph"),
            'focus_crop': patch.object(screencast_layout, 'focus_crop', return_value=(100, 100, 200, 200)),
            'split_filtergraph': patch.object(split_layout, 'split_filtergraph', return_value="test_graph"),
            'panel_filtergraph': patch.object(panel_layout, 'panel_filtergraph', return_value="test_graph"),
            'general_filtergraph': patch.object(reframe_v2, 'general_filtergraph', return_value="test_graph"),
            'full_width_content_height': patch.object(reframe_v2, 'full_width_content_height', return_value=100),
            'encode_scenes': patch.object(reframe_v2, 'encode_scenes'),
            'analyze_trajectory': patch.object(reframe_v2, '_analyze_trajectory', return_value=[100]*60),
            'punch_in_enabled': patch.object(punch_in, 'ENABLED', False),
            'screencast_enabled': patch.object(screencast_layout, 'ENABLED', True),
            'panel_enabled': patch.object(panel_layout, 'ENABLED', True),
            'split_min_coexistence': patch.object(split_layout, 'MIN_COEXISTENCE', 0.5),
            'active_speaker_enabled': patch.object(active_speaker, 'ENABLED', False),
            'watermark_logo': patch.object(m, 'watermark_logo_path', return_value=None),
        }

        # Start all patches
        for p in patches.values():
            p.start()

        try:
            # Enable the flag
            monkeypatch.setenv("PERSIST_RENDER_DECISIONS", "1")

            output_path = str(tmp_path / "output.mp4")

            # Import and call render
            from reframe_v2 import render
            render(video_path, output_path, aspect_ratio=9/16)

            # Verify JSON was created
            decisions_path = str(tmp_path / "output_render_decisions.json")
            assert os.path.exists(decisions_path)

            with open(decisions_path, "r") as f:
                data = json.load(f)

            # Verify structure
            assert data["source_video"] == video_path
            assert data["output_video"] == output_path
            assert data["aspect_ratio"] == 9/16
            assert data["output_resolution"] == [1080, 1920]
            assert data["source_resolution"] == [1280, 720]
            assert len(data["scenes"]) == 6

            # Verify each scene has the expected layout and required fields
            expected_layouts = ['TRACK', 'GENERAL', 'SPLIT', 'PANEL', 'WIDE', 'INSET']
            for i, (scene, expected) in enumerate(zip(data["scenes"], expected_layouts)):
                assert scene["scene_index"] == i
                assert scene["layout"] == expected
                assert "start_time" in scene
                assert "end_time" in scene
                assert "duration" in scene

                # Layout-specific fields
                if expected == 'TRACK':
                    assert "track_crop" in scene
                    assert "crop_w" in scene["track_crop"]
                    assert "crop_h" in scene["track_crop"]
                    assert "initial_x" in scene["track_crop"]
                elif expected == 'SPLIT':
                    assert "split_centres" in scene
                    assert "left" in scene["split_centres"]
                    assert "right" in scene["split_centres"]
                elif expected == 'PANEL':
                    assert "panel_geometry" in scene
                    assert len(scene["panel_geometry"]) == 3
                    for person in scene["panel_geometry"]:
                        assert "centre" in person
                        assert "neighbour_gap" in person
                        assert "tightness" in person
                        assert "crop_w" in person
                        assert "crop_h" in person
                        assert "crop_x" in person
                        assert "crop_y" in person
                        assert "upscale_factor" in person
                        assert isinstance(person["upscale_factor"], float)
                        assert person["upscale_factor"] > 0
                # GENERAL, WIDE, INSET have no extra fields - just the base ones
        finally:
            # Stop all patches
            for p in patches.values():
                p.stop()
