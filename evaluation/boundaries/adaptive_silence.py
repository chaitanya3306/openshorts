#!/usr/bin/env python3
"""
Adaptive silence detection: noise floor = 10th-percentile frame loudness + 6dB.
"""
import subprocess
import json
import os
import sys
import numpy as np


def get_frame_loudness(video_path, window=0.1):
    """
    Get per-frame loudness (RMS in dB) using ffmpeg astats.
    Returns list of dB values.
    """
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-i", video_path,
        "-af", f"astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-",
        "-f", "null", "-"
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        output = result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        print(f"Timeout on {video_path}")
        return []
    except Exception as e:
        print(f"Error: {e}")
        return []

    loudness = []
    for line in output.split('\n'):
        if 'lavfi.astats.Overall.RMS_level=' in line:
            try:
                # Format: lavfi.astats.Overall.RMS_level=-23.45
                db = float(line.split('lavfi.astats.Overall.RMS_level=')[1].split()[0])
                loudness.append(db)
            except (ValueError, IndexError):
                pass

    return loudness


def get_adaptive_threshold(video_path, percentile=10, offset_db=6):
    """
    Compute adaptive silence threshold: percentile-th percentile of frame loudness + offset_db.
    """
    loudness = get_frame_loudness(video_path)
    if not loudness:
        return -35  # fallback

    p10 = np.percentile(loudness, percentile)
    threshold = p10 + offset_db
    # Clamp to reasonable range
    threshold = max(-60, min(-15, threshold))
    return round(threshold, 1)


def run_silencedetect(video_path, start_time, end_time, noise_db, min_duration):
    """Run ffmpeg silencedetect on a segment."""
    duration = end_time - start_time
    if duration <= 0:
        return []

    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "info",
        "-ss", str(start_time), "-t", str(duration),
        "-i", video_path,
        "-af", f"silencedetect=noise={noise_db}dB:d={min_duration}",
        "-f", "null", "-"
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        output = result.stderr
    except Exception as e:
        print(f"Error: {e}")
        return []

    silences = []
    for line in output.split('\n'):
        if 'silence_start:' in line:
            parts = line.split()
            try:
                silence_start = float(parts[parts.index('silence_start:') + 1])
            except (ValueError, IndexError):
                continue
        elif 'silence_end:' in line:
            parts = line.split()
            try:
                silence_end = float(parts[parts.index('silence_end:') + 1])
                silence_duration = float(parts[parts.index('silence_duration:') + 1])
                silences.append((silence_start + start_time, silence_end + start_time, silence_duration))
            except (ValueError, IndexError):
                continue
    return silences


def verify_boundary(video_path, cut_time, noise_db, min_silence, window=0.5):
    """Verify a single cut point."""
    search_start = max(0, cut_time - window)
    search_end = cut_time + window
    silences = run_silencedetect(video_path, search_start, search_end, noise_db, min_silence)

    has_silence_nearby = False
    in_silence = False
    nearest_silence_dist = float('inf')

    for s_start, s_end, s_dur in silences:
        if s_start <= cut_time <= s_end:
            in_silence = True
            has_silence_nearby = True
            nearest_silence_dist = 0.0
        else:
            dist = min(abs(cut_time - s_start), abs(cut_time - s_end))
            if dist < nearest_silence_dist:
                nearest_silence_dist = dist
            if dist <= 0.3:
                has_silence_nearby = True

    in_speech = not has_silence_nearby
    return {
        "has_silence_nearby": has_silence_nearby,
        "in_silence": in_silence,
        "in_speech": in_speech,
        "nearest_silence_dist": round(nearest_silence_dist, 3) if nearest_silence_dist != float('inf') else None,
        "silences": silences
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
    min_silence = 0.15
    window = 0.5

    print("Computing adaptive thresholds...")
    thresholds = {}
    for vid in video_ids:
        video_path = os.path.join(video_dir, f"{vid}.mp4")
        thresh = get_adaptive_threshold(video_path)
        thresholds[vid] = thresh
        print(f"  Video {vid}: adaptive threshold = {thresh} dB")

    print("\nRunning verification with adaptive thresholds...")
    all_results = {}

    for vid in video_ids:
        video_path = os.path.join(video_dir, f"{vid}.mp4")
        metadata_path = os.path.join(metadata_dir, vid, f"{vid}_metadata.json")
        noise_db = thresholds[vid]

        clips = load_clips(metadata_path)

        in_near = 0
        in_sil = 0
        in_sp = 0

        for clip in clips:
            for boundary_name, cut_time in [("start", clip["start"]), ("end", clip["end"])]:
                res = verify_boundary(video_path, cut_time, noise_db, min_silence, window)
                if res["has_silence_nearby"]:
                    in_near += 1
                if res["in_silence"]:
                    in_sil += 1
                if res["in_speech"]:
                    in_sp += 1

        total = len(clips) * 2
        all_results[vid] = {
            "noise_db": noise_db,
            "in_near": in_near,
            "in_sil": in_sil,
            "in_sp": in_sp,
            "total": total
        }
        print(f"Video {vid} (thresh={noise_db}dB): in/near={in_near}/{total} ({in_near/total*100:.1f}%), inside={in_sil}/{total} ({in_sil/total*100:.1f}%), speech={in_sp}/{total} ({in_sp/total*100:.1f}%)")

    # Aggregate
    total_all = sum(r["total"] for r in all_results.values())
    in_near_all = sum(r["in_near"] for r in all_results.values())
    in_sil_all = sum(r["in_sil"] for r in all_results.values())
    in_sp_all = sum(r["in_sp"] for r in all_results.values())

    print(f"\nAGGREGATE (adaptive): in/near={in_near_all}/{total_all} ({in_near_all/total_all*100:.1f}%), inside={in_sil_all}/{total_all} ({in_sil_all/total_all*100:.1f}%), speech={in_sp_all}/{total_all} ({in_sp_all/total_all*100:.1f}%)")

    # Per-video detail for adaptive
    print("\nPer-video adaptive results:")
    for vid in video_ids:
        r = all_results[vid]
        print(f"  {vid}: thresh={r['noise_db']}dB, in/near={r['in_near']}/{r['total']} ({r['in_near']/r['total']*100:.1f}%)")


if __name__ == "__main__":
    main()