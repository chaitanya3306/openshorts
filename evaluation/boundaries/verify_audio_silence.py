#!/usr/bin/env python3
"""
Audio-based clip boundary verifier using ffmpeg silencedetect.

For each final clip boundary (start and end), runs ffmpeg silencedetect
on the source audio in a ±0.5s window and reports:
- Whether the cut sits inside or within 0.3s of a real silence
- Whether the cut is in the middle of speech
- The audio level at the cut point

This provides transcript-independent verification.
"""
import json
import subprocess
import sys
import os
import argparse
from pathlib import Path


def run_silencedetect(video_path, start_time, end_time, noise_db=-35, min_duration=0.15):
    """
    Run ffmpeg silencedetect on a segment of the video.

    Returns list of (silence_start, silence_end, silence_duration) tuples.
    """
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
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        output = result.stderr
    except subprocess.TimeoutExpired:
        print(f"  Timeout on {video_path} [{start_time:.2f}-{end_time:.2f}]")
        return []
    except Exception as e:
        print(f"  Error running ffmpeg: {e}")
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
                # Adjust to absolute timeline
                silences.append((silence_start + start_time, silence_end + start_time, silence_duration))
            except (ValueError, IndexError):
                continue

    return silences


def get_audio_level(video_path, timestamp, window=0.1):
    """
    Get approximate audio level (dB) at a specific timestamp using ffmpeg volumedetect.
    """
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "info",
        "-ss", str(max(0, timestamp - window/2)), "-t", str(window),
        "-i", video_path,
        "-af", "volumedetect",
        "-f", "null", "-"
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        output = result.stderr
    except Exception:
        return None

    for line in output.split('\n'):
        if 'mean_volume:' in line:
            try:
                return float(line.split('mean_volume:')[1].split('dB')[0].strip())
            except (ValueError, IndexError):
                pass
    return None


def verify_boundary_audio(video_path, cut_time, window=0.5, noise_db=-35, min_silence=0.15):
    """
    Verify a single cut point against audio silence.

    Returns dict with:
    - has_silence_nearby: bool (silence within 0.3s of cut)
    - in_silence: bool (cut falls inside a detected silence)
    - in_speech: bool (cut is in speech, not near silence)
    - nearest_silence_dist: float (distance to nearest silence edge)
    - audio_level_db: float or None
    - silence_details: list of (start, end, dur) near cut
    """
    search_start = max(0, cut_time - window)
    search_end = cut_time + window

    silences = run_silencedetect(video_path, search_start, search_end, noise_db, min_silence)

    audio_level = get_audio_level(video_path, cut_time)

    has_silence_nearby = False
    in_silence = False
    nearest_silence_dist = float('inf')

    for s_start, s_end, s_dur in silences:
        # Check if cut is inside this silence
        if s_start <= cut_time <= s_end:
            in_silence = True
            has_silence_nearby = True
            nearest_silence_dist = 0.0
        else:
            # Distance to silence edges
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
        "audio_level_db": round(audio_level, 1) if audio_level is not None else None,
        "silence_details": [(round(s,3), round(e,3), round(d,3)) for s,e,d in silences]
    }


def load_final_clips(metadata_path):
    """Load final clipped times from metadata."""
    with open(metadata_path) as f:
        data = json.load(f)

    clips = []
    for clip_data in data["shorts"]:
        clips.append({
            "index": clip_data.get("index", len(clips) + 1),
            "title": clip_data["video_title_for_youtube_short"],
            "start": clip_data["start"],
            "end": clip_data["end"],
        })
    clips.sort(key=lambda c: c["start"])
    for i, c in enumerate(clips):
        c["index"] = i + 1
    return clips


def main():
    parser = argparse.ArgumentParser(description="Verify clip boundaries against audio silence")
    parser.add_argument("video_id", help="Video ID (01-07)")
    parser.add_argument("--video-dir", default="E:/openshorts_benchmark/videos_h264", help="Source video directory")
    parser.add_argument("--metadata-dir", default="E:/openshorts_benchmark/runs/snap8", help="Metadata directory")
    parser.add_argument("--noise-db", type=int, default=-35, help="Silence threshold in dB")
    parser.add_argument("--min-silence", type=float, default=0.15, help="Minimum silence duration")
    parser.add_argument("--window", type=float, default=0.5, help="Search window around cut (seconds)")
    args = parser.parse_args()

    video_id = args.video_id.zfill(2)
    video_path = os.path.join(args.video_dir, f"{video_id}.mp4")
    metadata_path = os.path.join(args.metadata_dir, video_id, f"{video_id}_metadata.json")

    if not os.path.exists(video_path):
        print(f"Video not found: {video_path}")
        return 1
    if not os.path.exists(metadata_path):
        print(f"Metadata not found: {metadata_path}")
        return 1

    clips = load_final_clips(metadata_path)

    print(f"Audio verification for Video {video_id}")
    print(f"Video: {video_path}")
    print(f"Parameters: noise={args.noise_db}dB, min_silence={args.min_silence}s, window=+/-{args.window}s")
    print("=" * 80)

    results = []
    for clip in clips:
        print(f"\nClip {clip['index']}: {clip['title']}")
        print(f"  Start: {clip['start']:.2f}s, End: {clip['end']:.2f}s")

        start_result = verify_boundary_audio(video_path, clip['start'], args.window, args.noise_db, args.min_silence)
        end_result = verify_boundary_audio(video_path, clip['end'], args.window, args.noise_db, args.min_silence)

        print(f"  START cut at {clip['start']:.2f}s:")
        print(f"    In silence: {start_result['in_silence']}, Near silence (<=0.3s): {start_result['has_silence_nearby']}, In speech: {start_result['in_speech']}")
        ns = start_result['nearest_silence_dist']
        al = start_result['audio_level_db']
        print(f"    Nearest silence: {ns if ns is not None else 'N/A'}s, Audio level: {al if al is not None else 'N/A'}dB")
        if start_result['silence_details']:
            for s, e, d in start_result['silence_details']:
                print(f"    Silence: {s:.2f}-{e:.2f} ({d:.2f}s)")

        print(f"  END cut at {clip['end']:.2f}s:")
        print(f"    In silence: {end_result['in_silence']}, Near silence (<=0.3s): {end_result['has_silence_nearby']}, In speech: {end_result['in_speech']}")
        ns = end_result['nearest_silence_dist']
        al = end_result['audio_level_db']
        print(f"    Nearest silence: {ns if ns is not None else 'N/A'}s, Audio level: {al if al is not None else 'N/A'}dB")
        if end_result['silence_details']:
            for s, e, d in end_result['silence_details']:
                print(f"    Silence: {s:.2f}-{e:.2f} ({d:.2f}s)")

        results.append({
            "clip": clip,
            "start": start_result,
            "end": end_result
        })

    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)

    total_boundaries = len(clips) * 2
    near_silence = sum(1 for r in results if r['start']['has_silence_nearby']) + sum(1 for r in results if r['end']['has_silence_nearby'])
    in_silence = sum(1 for r in results if r['start']['in_silence']) + sum(1 for r in results if r['end']['in_silence'])
    in_speech = sum(1 for r in results if r['start']['in_speech']) + sum(1 for r in results if r['end']['in_speech'])

    print(f"Total boundaries: {total_boundaries}")
    print(f"In/near silence (<=0.3s): {near_silence}/{total_boundaries} ({near_silence/total_boundaries*100:.1f}%)")
    print(f"Inside silence: {in_silence}/{total_boundaries} ({in_silence/total_boundaries*100:.1f}%)")
    print(f"In speech (no silence nearby): {in_speech}/{total_boundaries} ({in_speech/total_boundaries*100:.1f}%)")

    # Per-clip summary
    for r in results:
        c = r['clip']
        s_near = r['start']['has_silence_nearby']
        e_near = r['end']['has_silence_nearby']
        print(f"  Clip {c['index']}: start={'OK' if s_near else 'FAIL'}, end={'OK' if e_near else 'FAIL'}  ({c['title'][:40]})")

    return 0


if __name__ == "__main__":
    sys.exit(main())