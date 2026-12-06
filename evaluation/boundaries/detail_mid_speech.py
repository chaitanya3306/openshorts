#!/usr/bin/env python3
"""
Detail analysis of mid-speech boundaries: distance to nearest silence within ±3s,
whether moving there keeps clip 15-60s, audio level at cut.
"""
import subprocess
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from evaluation.boundaries.verify_audio_silence import load_final_clips, run_silencedetect, get_audio_level


def verify_boundary_detail(video_path, cut_time, noise_db=-30, min_silence=0.1, window=3.0):
    """Verify a single cut point with ±3s window."""
    search_start = max(0, cut_time - window)
    search_end = cut_time + window
    silences = run_silencedetect(video_path, search_start, search_end, noise_db, min_silence)

    audio_level = get_audio_level(video_path, cut_time)

    nearest_silence_dist = float('inf')
    nearest_silence_info = None

    for s_start, s_end, s_dur in silences:
        if s_start <= cut_time <= s_end:
            dist = 0.0
            edge = "inside"
        else:
            dist_to_start = abs(cut_time - s_start)
            dist_to_end = abs(cut_time - s_end)
            if dist_to_start < dist_to_end:
                dist = dist_to_start
                edge = "start"
            else:
                dist = dist_to_end
                edge = "end"

        if dist < nearest_silence_dist:
            nearest_silence_dist = dist
            nearest_silence_info = {
                "dist": dist,
                "edge": edge,
                "silence_start": s_start,
                "silence_end": s_end,
                "silence_dur": s_dur
            }

    return {
        "audio_level_db": round(audio_level, 1) if audio_level is not None else None,
        "nearest_silence_dist": round(nearest_silence_dist, 3) if nearest_silence_dist != float('inf') else None,
        "nearest_silence": nearest_silence_info,
        "silences_found": len(silences)
    }


def load_clips(metadata_path):
    """Load final clips from metadata."""
    with open(metadata_path) as f:
        data = json.load(f)
    clips = []
    for clip_data in data["shorts"]:
        clips.append({
            "index": len(clips) + 1,
            "title": clip_data["video_title_for_youtube_short"],
            "start": clip_data["start"],
            "end": clip_data["end"],
        })
    clips.sort(key=lambda c: c["start"])
    return clips


def main():
    video_dir = "E:/openshorts_benchmark/videos_h264"
    metadata_dir = "E:/openshorts_benchmark/runs/snap8"
    video_ids = ["01", "02", "03", "04", "05", "06", "07"]
    noise_db = -30
    min_silence = 0.1
    window = 3.0

    print("Mid-speech boundary detail analysis (noise=-30dB, min_silence=0.1s, window=±3s)")
    print("=" * 100)

    mid_speech_count = 0

    for vid in video_ids:
        video_path = os.path.join(video_dir, f"{vid}.mp4")
        metadata_path = os.path.join(metadata_dir, vid, f"{vid}_metadata.json")

        clips = load_clips(metadata_path)

        for clip in clips:
            for boundary_name, cut_time in [("start", clip["start"]), ("end", clip["end"])]:
                res = verify_boundary_detail(video_path, cut_time, noise_db, min_silence, window)

                in_speech = res["nearest_silence_dist"] is None or res["nearest_silence_dist"] > 0.3

                if in_speech:
                    mid_speech_count += 1

                    # Check if moving to nearest silence keeps clip 15-60s
                    if res["nearest_silence"]:
                        ns = res["nearest_silence"]
                        new_cut = ns["silence_start"] if ns["edge"] == "start" else ns["silence_end"]

                        if boundary_name == "start":
                            new_start = new_cut
                            new_end = clip["end"]
                        else:
                            new_start = clip["start"]
                            new_end = new_cut

                        new_dur = new_end - new_start
                        keeps_duration = 15.0 <= new_dur <= 60.0
                    else:
                        new_cut = None
                        keeps_duration = False

                    print(f"\nVideo {vid} Clip {clip['index']} ({boundary_name.upper()} at {cut_time:.2f}s): {clip['title'][:50]}")
                    print(f"  Audio level: {res['audio_level_db']} dB")
                    print(f"  Nearest silence: {res['nearest_silence_dist']}s away")
                    if res["nearest_silence"]:
                        ns = res["nearest_silence"]
                        print(f"    Silence at [{ns['silence_start']:.2f}, {ns['silence_end']:.2f}] ({ns['silence_dur']:.2f}s), edge={ns['edge']}")
                        print(f"    Moving cut to {new_cut:.2f}s -> new duration {new_dur:.1f}s -> {'KEEPS' if keeps_duration else 'BREAKS'} 15-60s")
                    else:
                        print(f"    NO SILENCE found within ±3s")

    print(f"\n{'='*100}")
    print(f"Total mid-speech boundaries: {mid_speech_count}")


if __name__ == "__main__":
    main()