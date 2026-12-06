#!/usr/bin/env python3
"""
Create blind kit v2: 20 three-second previews from SOURCE videos around cuts
chosen by policies A, B, C for the same proposed clips.

Videos: 01, 04 (suspect) + 02, 03, 05 (three others)
5 videos × 4 previews each = 20 previews
Each video: 2 clips × 2 boundaries (start+end) = 4 previews
Distribute policies evenly across clips.
"""
import os
import sys
import json
import random
import subprocess
import csv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from evaluation.boundaries.policies import (
    policy_A_current,
    policy_B_min_gap_02,
    policy_C_tiered,
    load_words,
    load_proposed_clips,
    get_video_duration,
)


def extract_clip(source_path: str, output_path: str, center_time: float, duration: float = 3.0) -> bool:
    """Extract a clip centered at center_time with given duration."""
    start = max(0, center_time - duration/2)
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-ss", str(start), "-t", str(duration),
        "-i", source_path,
        "-c", "copy",
        "-y", output_path
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=60)
        return True
    except subprocess.CalledProcessError:
        # Try with re-encode if copy fails (keyframe issues)
        cmd = [
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-ss", str(start), "-t", str(duration),
            "-i", source_path,
            "-c:v", "libx264", "-preset", "fast", "-crf", "22",
            "-c:a", "aac", "-b:a", "128k",
            "-y", output_path
        ]
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=120)
            return True
        except subprocess.CalledProcessError:
            return False


def main():
    video_ids = ["01", "02", "03", "04", "05"]  # 01, 04 suspect + 02, 03, 05 others
    metadata_dir = "E:/openshorts_benchmark/runs/snap8"
    video_dir = "E:/openshorts_benchmark/videos_h264"
    output_dir = "E:/openshorts_benchmark/cutcheck2"

    os.makedirs(output_dir, exist_ok=True)

    # For each video, get proposed clips and apply all 3 policies
    all_previews = []  # (video_id, clip_idx, policy, boundary, cut_time, title)

    for vid in video_ids:
        metadata_path = f"{metadata_dir}/{vid}/{vid}_metadata.json"
        video_path = f"{video_dir}/{vid}.mp4"

        words = load_words(metadata_path)
        proposed_clips = load_proposed_clips(metadata_path)
        video_duration = get_video_duration(metadata_path)

        # Select up to 4 clips per video (or all if fewer)
        clips_to_use = proposed_clips[:4]

        for clip in clips_to_use:
            # Policy A
            a_start, a_end, a_stype, a_etype = policy_A_current(
                clip["start"], clip["end"], words, video_duration
            )
            # Policy B
            b_start, b_end, b_stype, b_etype = policy_B_min_gap_02(
                clip["start"], clip["end"], words, video_duration
            )
            # Policy C
            c_start, c_end, c_stype, c_etype = policy_C_tiered(
                clip["start"], clip["end"], words, video_duration, video_path
            )

            # Add both start and end cuts for each policy
            for policy_name, start, end in [
                ("A", a_start, a_end),
                ("B", b_start, b_end),
                ("C", c_start, c_end),
            ]:
                all_previews.append({
                    "video_id": vid,
                    "clip_idx": clip["index"],
                    "clip_title": clip["title"],
                    "policy": policy_name,
                    "boundary": "start",
                    "cut_time": start,
                    "proposed_time": clip["start"],
                })
                all_previews.append({
                    "video_id": vid,
                    "clip_idx": clip["index"],
                    "clip_title": clip["title"],
                    "policy": policy_name,
                    "boundary": "end",
                    "cut_time": end,
                    "proposed_time": clip["end"],
                })

    print(f"Total candidate previews: {len(all_previews)}")

    # We want exactly 20 previews with balanced policy representation.
    # 5 videos × 4 previews each = 20
    # Each video: 2 clips × 2 boundaries (start+end) = 4 previews
    # Distribute policies: aim for ~7 per policy

    selected = []
    for vid in video_ids:
        vid_previews = [p for p in all_previews if p["video_id"] == vid]
        # Group by clip
        clips_dict = {}
        for p in vid_previews:
            key = (p["clip_idx"], p["clip_title"])
            if key not in clips_dict:
                clips_dict[key] = []
            clips_dict[key].append(p)

        # Pick 2 clips from this video
        clip_keys = list(clips_dict.keys())
        random.seed(42 + int(vid))  # Different seed per video for variety
        random.shuffle(clip_keys)
        chosen_clips = clip_keys[:2]

        for ci, key in enumerate(chosen_clips):
            clip_previews = clips_dict[key]
            # For each clip, pick one start and one end
            # Rotate policies: clip 0 gets A start + B end, clip 1 gets B start + C end
            starts = [p for p in clip_previews if p["boundary"] == "start"]
            ends = [p for p in clip_previews if p["boundary"] == "end"]

            if starts and ends:
                # Group by policy
                starts_by_policy = {}
                ends_by_policy = {}
                for p in starts:
                    starts_by_policy.setdefault(p["policy"], []).append(p)
                for p in ends:
                    ends_by_policy.setdefault(p["policy"], []).append(p)

                # Pick policies to ensure variety across clips
                if ci == 0:
                    # First clip: pick A start, B end
                    start_pol = "A" if "A" in starts_by_policy else list(starts_by_policy.keys())[0]
                    end_pol = "B" if "B" in ends_by_policy else list(ends_by_policy.keys())[0]
                else:
                    # Second clip: pick B start, C end
                    start_pol = "B" if "B" in starts_by_policy else list(starts_by_policy.keys())[0]
                    end_pol = "C" if "C" in ends_by_policy else list(ends_by_policy.keys())[0]

                if start_pol in starts_by_policy:
                    random.shuffle(starts_by_policy[start_pol])
                    selected.append(starts_by_policy[start_pol][0])
                if end_pol in ends_by_policy:
                    random.shuffle(ends_by_policy[end_pol])
                    selected.append(ends_by_policy[end_pol][0])

    print(f"Selected previews: {len(selected)}")

    # Shuffle and assign numeric names
    random.seed(42)
    random.shuffle(selected)

    key_rows = []
    for i, preview in enumerate(selected, 1):
        output_name = f"preview_{i:02d}.mp4"
        output_path = os.path.join(output_dir, output_name)
        source_path = os.path.join(video_dir, f"{preview['video_id']}.mp4")

        print(f"Extracting {output_name}: Video {preview['video_id']} Clip {preview['clip_idx']} "
              f"{preview['boundary'].upper()} at {preview['cut_time']:.2f}s (policy {preview['policy']})")

        success = extract_clip(source_path, output_path, preview["cut_time"], 3.0)

        if success:
            key_rows.append({
                "file": output_name,
                "video": preview["video_id"],
                "clip": preview["clip_idx"],
                "clip_title": preview["clip_title"][:60],
                "policy": preview["policy"],
                "boundary": preview["boundary"],
                "cut_time": round(preview["cut_time"], 2),
                "proposed_time": round(preview["proposed_time"], 2),
                "shift": round(preview["cut_time"] - preview["proposed_time"], 2),
            })
            print(f"  OK")
        else:
            print(f"  FAILED")

    # Write key.csv
    key_path = os.path.join(output_dir, "key_v2.csv")
    with open(key_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["file", "video", "clip", "clip_title", "policy", "boundary", "cut_time", "proposed_time", "shift"])
        writer.writeheader()
        writer.writerows(key_rows)

    print(f"\nKey written to {key_path}")
    print(f"Extracted {len(key_rows)} previews to {output_dir}")

    # Print summary by policy
    for policy in ["A", "B", "C"]:
        policy_previews = [r for r in key_rows if r["policy"] == policy]
        print(f"\nPolicy {policy}: {len(policy_previews)} previews")
        for r in policy_previews:
            print(f"  {r['file']}: V{r['video']} C{r['clip']} {r['boundary']} @ {r['cut_time']}s (shift={r['shift']:.2f}s)")


if __name__ == "__main__":
    main()