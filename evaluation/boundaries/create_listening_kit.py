#!/usr/bin/env python3
"""
Create listening kit: extract 3s around 16 cut points (8 verified-in-silence, 8 mid-speech)
from SOURCE videos. Save as shuffled mp4s with key.csv.
"""
import subprocess
import json
import os
import sys
import random
import csv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from evaluation.boundaries.verify_audio_silence import load_final_clips, run_silencedetect


def classify_boundary(video_path, cut_time, noise_db=-30, min_silence=0.1, window=0.5):
    """Classify a boundary as in/near silence or mid-speech."""
    search_start = max(0, cut_time - window)
    search_end = cut_time + window
    silences = run_silencedetect(video_path, search_start, search_end, noise_db, min_silence)

    has_silence_nearby = False
    for s_start, s_end, s_dur in silences:
        if s_start <= cut_time <= s_end:
            has_silence_nearby = True
            break
        dist = min(abs(cut_time - s_start), abs(cut_time - s_end))
        if dist <= 0.3:
            has_silence_nearby = True
            break

    return "verified" if has_silence_nearby else "mid_speech"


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


def extract_clip(source_path, output_path, center_time, duration=3.0):
    """Extract a clip centered at center_time with given duration."""
    start = max(0, center_time - duration/2)
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-ss", str(start), "-t", str(duration),
        "-i", source_path,
        "-c", "copy",  # fast copy, no re-encode
        "-y", output_path
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=60)
        return True
    except subprocess.CalledProcessError as e:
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
        except subprocess.CalledProcessError as e2:
            print(f"Failed to extract {output_path}: {e2}")
            return False


def main():
    video_dir = "E:/openshorts_benchmark/videos_h264"
    metadata_dir = "E:/openshorts_benchmark/runs/snap8"
    output_dir = "E:/openshorts_benchmark/cutcheck"
    video_ids = ["01", "02", "03", "04", "05", "06", "07"]

    os.makedirs(output_dir, exist_ok=True)

    # First, classify all boundaries
    all_boundaries = []  # (vid, clip_idx, boundary_name, cut_time, title, classification)

    for vid in video_ids:
        video_path = os.path.join(video_dir, f"{vid}.mp4")
        metadata_path = os.path.join(metadata_dir, vid, f"{vid}_metadata.json")
        clips = load_clips(metadata_path)

        for clip in clips:
            for boundary_name, cut_time in [("start", clip["start"]), ("end", clip["end"])]:
                cls = classify_boundary(video_path, cut_time)
                all_boundaries.append({
                    "vid": vid,
                    "clip_idx": clip["index"],
                    "boundary": boundary_name,
                    "cut_time": cut_time,
                    "title": clip["title"],
                    "classification": cls
                })

    # Separate verified and mid-speech
    verified = [b for b in all_boundaries if b["classification"] == "verified"]
    mid_speech = [b for b in all_boundaries if b["classification"] == "mid_speech"]

    print(f"Total verified: {len(verified)}")
    print(f"Total mid-speech: {len(mid_speech)}")

    # Select 8 verified (evenly across videos)
    verified_by_vid = {}
    for b in verified:
        vid = b["vid"]
        if vid not in verified_by_vid:
            verified_by_vid[vid] = []
        verified_by_vid[vid].append(b)

    selected_verified = []
    for vid in video_ids:
        if vid in verified_by_vid and verified_by_vid[vid]:
            selected_verified.append(verified_by_vid[vid][0])

    # If we need more, take from videos with most
    while len(selected_verified) < 8:
        for vid in video_ids:
            if vid in verified_by_vid and len(verified_by_vid[vid]) > 1:
                selected_verified.append(verified_by_vid[vid].pop(1))
                if len(selected_verified) >= 8:
                    break
        if len(selected_verified) >= 8:
            break

    # Select 8 mid-speech (evenly across videos that have them)
    mid_by_vid = {}
    for b in mid_speech:
        vid = b["vid"]
        if vid not in mid_by_vid:
            mid_by_vid[vid] = []
        mid_by_vid[vid].append(b)

    selected_mid = []
    for vid in video_ids:
        if vid in mid_by_vid and mid_by_vid[vid]:
            selected_mid.append(mid_by_vid[vid][0])

    while len(selected_mid) < 8:
        for vid in video_ids:
            if vid in mid_by_vid and len(mid_by_vid[vid]) > len([b for b in selected_mid if b["vid"] == vid]):
                # Find next unused
                for b in mid_by_vid[vid]:
                    if b not in selected_mid:
                        selected_mid.append(b)
                        if len(selected_mid) >= 8:
                            break
                if len(selected_mid) >= 8:
                    break
        if len(selected_mid) >= 8:
            break

    print(f"\nSelected verified ({len(selected_verified)}):")
    for b in selected_verified:
        print(f"  Video {b['vid']} Clip {b['clip_idx']} {b['boundary'].upper()} at {b['cut_time']:.2f}s: {b['title'][:50]}")

    print(f"\nSelected mid-speech ({len(selected_mid)}):")
    for b in selected_mid:
        print(f"  Video {b['vid']} Clip {b['clip_idx']} {b['boundary'].upper()} at {b['cut_time']:.2f}s: {b['title'][:50]}")

    # Combine and shuffle
    all_selected = selected_verified + selected_mid
    random.seed(42)  # Deterministic shuffle
    random.shuffle(all_selected)

    # Extract clips and write key
    key_rows = []
    for i, b in enumerate(all_selected, 1):
        output_name = f"cut_{i:02d}.mp4"
        output_path = os.path.join(output_dir, output_name)
        source_path = os.path.join(video_dir, f"{b['vid']}.mp4")

        print(f"\nExtracting {output_name} from Video {b['vid']} at {b['cut_time']:.2f}s...")
        success = extract_clip(source_path, output_path, b["cut_time"], 3.0)

        if success:
            key_rows.append({
                "file": output_name,
                "video": b["vid"],
                "clip": b["clip_idx"],
                "boundary": b["boundary"],
                "cut_time": round(b["cut_time"], 2),
                "classification": b["classification"],
                "title": b["title"]
            })
            print(f"  OK")
        else:
            print(f"  FAILED")

    # Write key.csv
    key_path = os.path.join(output_dir, "key.csv")
    with open(key_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["file", "video", "clip", "boundary", "cut_time", "classification", "title"])
        writer.writeheader()
        writer.writerows(key_rows)

    print(f"\nKey written to {key_path}")
    print(f"Extracted {len(key_rows)} clips to {output_dir}")

    # Print key for verification (but user won't open until after listening)
    print("\n=== KEY (DO NOT OPEN UNTIL AFTER LISTENING) ===")
    for row in key_rows:
        print(f"{row['file']}: Video {row['video']} Clip {row['clip']} {row['boundary'].upper()} @ {row['cut_time']}s -> {row['classification']}")


if __name__ == "__main__":
    main()