#!/usr/bin/env python3
"""
Apply boundary snap to baseline clips using the new boundary_snap module.
Generates snapped clips for different BOUNDARY_SNAP_SECONDS values.
"""
import json
import sys
sys.path.insert(0, r"C:\Users\shimp\OneDrive\Desktop\openshorts")

from boundary_snap import snap_clip_to_sentence_boundaries


def load_words(metadata_path):
    """Load full word list from metadata."""
    with open(metadata_path) as f:
        data = json.load(f)
    words = []
    for seg in data["transcript"]["segments"]:
        for w in seg.get("words", []):
            words.append({"w": w["word"], "s": w["start"], "e": w["end"]})
    return words


def load_baseline_clips(metadata_path):
    """Load clips from baseline metadata (word-snapped times)."""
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


def apply_boundary_snap(clips, words, video_duration, min_dur, max_dur, snap_seconds):
    """Apply boundary snap to all clips."""
    results = []
    for clip in clips:
        start, end = clip["start"], clip["end"]
        new_start, new_end, stype, etype = snap_clip_to_sentence_boundaries(
            start, end, words, video_duration, min_dur, max_dur, snap_seconds
        )
        results.append({
            "index": clip["index"],
            "title": clip["title"],
            "baseline_start": start,
            "baseline_end": end,
            "snapped_start": new_start,
            "snapped_end": new_end,
            "start_type": stype,
            "end_type": etype,
            "start_shift": new_start - start,
            "end_shift": new_end - end,
        })
    return results


def main():
    metadata_path = r"C:\openshorts_benchmark\runs\baseline_v1\01\01_metadata.json"
    words = load_words(metadata_path)
    clips = load_baseline_clips(metadata_path)

    # Get video duration from last word
    video_duration = words[-1]["e"] if words else 0.0
    min_dur, max_dur = 15.0, 60.0

    print(f"Video duration: {video_duration:.2f}s")
    print(f"Words: {len(words)}")
    print(f"Baseline clips: {len(clips)}")
    print()

    for snap_seconds in [4, 8, 12, 16, 20]:
        print(f"\n{'='*80}")
        print(f"BOUNDARY_SNAP_SECONDS = {snap_seconds}")
        print(f"{'='*80}")

        snapped = apply_boundary_snap(clips, words, video_duration, min_dur, max_dur, snap_seconds)

        print(f"{'#':>2}  {'Title':<40}  {'Baseline':>15}  {'Snapped':>15}  {'Shift':>10}  {'Types':>20}")
        print(f"{'-'*80}")
        for r in snapped:
            b_start, b_end = r["baseline_start"], r["baseline_end"]
            s_start, s_end = r["snapped_start"], r["snapped_end"]
            print(f"{r['index']:>2}  {r['title'][:40]:<40}  "
                  f"{b_start:>6.2f}-{b_end:<6.2f}  "
                  f"{s_start:>6.2f}-{s_end:<6.2f}  "
                  f"{r['start_shift']:>+6.2f}/{r['end_shift']:>+6.2f}  "
                  f"{r['start_type'][:8]}/{r['end_type'][:8]}")

        # Compute shift stats
        shifts = []
        for r in snapped:
            shifts.append(abs(r["start_shift"]))
            shifts.append(abs(r["end_shift"]))
        shifts_sorted = sorted(shifts)
        median = shifts_sorted[len(shifts_sorted)//2]
        max_shift = max(shifts)

        # Duration check
        dur_ok = all(min_dur <= r["snapped_end"] - r["snapped_start"] <= max_dur for r in snapped)

        print(f"\nShifts: median={median:.2f}s, max={max_shift:.2f}s")
        print(f"All clips 15-60s: {dur_ok}")

        # Save to JSON for verifier
        output = {
            "snap_seconds": snap_seconds,
            "clips": snapped
        }
        with open(f"evaluation/boundaries/snapped_{snap_seconds}s.json", "w") as f:
            json.dump(output, f, indent=2)
        print(f"Saved to evaluation/boundaries/snapped_{snap_seconds}s.json")


if __name__ == "__main__":
    main()