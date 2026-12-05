#!/usr/bin/env python3
"""
Real-data boundary analysis for video 01 baseline run.

Reads the transcript and clip metadata from the baseline run,
applies the boundary snap with different BOUNDARY_SNAP_SECONDS values,
and reports the results.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from clip_selection import snap_clip_to_words, clip_duration_bounds
from boundary_snap import snap_clip_to_sentence_boundaries, find_sentence_boundaries, get_boundary_params


def _word(w, s, e):
    return {"w": w, "s": s, "e": e}


def load_baseline_data():
    """Load transcript and clip data from baseline run."""
    metadata_path = r"C:\openshorts_benchmark\runs\baseline_v1\01\01_metadata.json"
    with open(metadata_path) as f:
        data = json.load(f)

    # Extract full word list
    words = []
    for seg in data["transcript"]["segments"]:
        for w in seg.get("words", []):
            words.append({"w": w["word"], "s": w["start"], "e": w["end"]})

    # Extract clips with proposed (Gemini raw) and actual (word-snapped) boundaries
    clips = []
    for clip_data in data["shorts"]:
        clips.append({
            "index": clip_data.get("index", len(clips) + 1),
            "title": clip_data["video_title_for_youtube_short"],
            "proposed_start": clip_data["proposed"][0],
            "proposed_end": clip_data["proposed"][1],
            "actual_start": clip_data["start"],
            "actual_end": clip_data["end"],
            "duration": clip_data["end"] - clip_data["start"],
        })

    # Sort by start time
    clips.sort(key=lambda c: c["actual_start"])

    # Re-index after sorting
    for i, c in enumerate(clips):
        c["index"] = i + 1

    video_duration = max(w["e"] for w in words) if words else 0

    return words, clips, video_duration, data["transcript"]["language"]


def analyze_clip_boundaries(words, clip, video_duration, min_dur, max_dur, boundary_snap_seconds):
    """Analyze a single clip with boundary snapping."""
    # First, word-snap the proposed boundaries (what the pipeline currently does)
    word_start, word_end = snap_clip_to_words(
        clip["proposed_start"], clip["proposed_end"], words, video_duration,
        min_duration=min_dur, max_duration=max_dur
    )

    # Then apply sentence-boundary snap
    params = {
        "boundary_snap_seconds": boundary_snap_seconds,
        "lead_pad": 0.10,
        "tail_pad": 0.25,
        "min_gap": 0.4,
    }

    sent_start, sent_end, start_type, end_type = snap_clip_to_sentence_boundaries(
        word_start, word_end, words, video_duration,
        min_dur, max_dur,
        params["boundary_snap_seconds"],
        params["lead_pad"],
        params["tail_pad"],
        params["min_gap"]
    )

    # Get first/last 8 words of the new clip
    new_words = [w for w in words if sent_start <= w["s"] < sent_end]
    first_8 = " ".join(w["w"].strip() for w in new_words[:8])
    last_8 = " ".join(w["w"].strip() for w in new_words[-8:])

    # Check if boundaries land on sentence ends or pauses >= 0.4s
    sentence_ends, sentence_starts = find_sentence_boundaries(words, 0.4)

    # Check start boundary
    start_on_boundary = False
    start_boundary_detail = ""
    for t in sentence_starts:
        if abs(t - sent_start) < 0.05:
            start_on_boundary = True
            start_boundary_detail = f"sentence_start at {t:.2f}"
            break
    for t in sentence_ends:
        if abs(t - sent_start) < 0.05:
            start_on_boundary = True
            start_boundary_detail = f"sentence_end at {t:.2f}"
            break
    if not start_on_boundary:
        # Check pauses
        for i in range(len(words) - 1):
            w1, w2 = words[i], words[i+1]
            gap = w2["s"] - w1["e"]
            if gap >= 0.4:
                if abs(w2["s"] - sent_start) < 0.05:
                    start_on_boundary = True
                    start_boundary_detail = f"pause_start at {w2['s']:.2f} (gap={gap:.2f})"
                    break
                if abs(w1["e"] - sent_start) < 0.05:
                    start_on_boundary = True
                    start_boundary_detail = f"pause_end at {w1['e']:.2f} (gap={gap:.2f})"
                    break

    # Check end boundary
    end_on_boundary = False
    end_boundary_detail = ""
    for t in sentence_ends:
        if abs(t - sent_end) < 0.05:
            end_on_boundary = True
            end_boundary_detail = f"sentence_end at {t:.2f}"
            break
    for t in sentence_starts:
        if abs(t - sent_end) < 0.05:
            end_on_boundary = True
            end_boundary_detail = f"sentence_start at {t:.2f}"
            break
    if not end_on_boundary:
        for i in range(len(words) - 1):
            w1, w2 = words[i], words[i+1]
            gap = w2["s"] - w1["e"]
            if gap >= 0.4:
                if abs(w1["e"] - sent_end) < 0.05:
                    end_on_boundary = True
                    end_boundary_detail = f"pause_end at {w1['e']:.2f} (gap={gap:.2f})"
                    break
                if abs(w2["s"] - sent_end) < 0.05:
                    end_on_boundary = True
                    end_boundary_detail = f"pause_start at {w2['s']:.2f} (gap={gap:.2f})"
                    break

    return {
        "index": clip["index"],
        "title": clip["title"],
        "proposed": [clip["proposed_start"], clip["proposed_end"]],
        "word_snapped": [word_start, word_end],
        "sentence_snapped": [sent_start, sent_end],
        "start_shift": round(sent_start - word_start, 3),
        "end_shift": round(sent_end - word_end, 3),
        "new_duration": round(sent_end - sent_start, 3),
        "start_type": start_type,
        "end_type": end_type,
        "start_on_boundary": start_on_boundary,
        "start_boundary_detail": start_boundary_detail,
        "end_on_boundary": end_on_boundary,
        "end_boundary_detail": end_boundary_detail,
        "first_8_words": first_8,
        "last_8_words": last_8,
    }


def main():
    print("=" * 80)
    print("BOUNDARY ANALYSIS — Video 01 (Solo Talking Head)")
    print("=" * 80)

    words, clips, video_duration, language = load_baseline_data()
    min_dur, max_dur = clip_duration_bounds()

    print(f"\nVideo duration: {video_duration:.1f}s")
    print(f"Transcript language: {language}")
    print(f"Total words: {len(words)}")
    print(f"Clip duration bounds: {min_dur}s - {max_dur}s")
    print(f"Clips to analyze: {len(clips)}")

    for snap_seconds in [8.0, 4.0]:
        print(f"\n{'='*80}")
        print(f"BOUNDARY_SNAP_SECONDS = {snap_seconds}")
        print(f"{'='*80}")

        results = []
        for clip in clips:
            result = analyze_clip_boundaries(words, clip, video_duration, min_dur, max_dur, snap_seconds)
            results.append(result)

            print(f"\n--- Clip {result['index']}: {result['title']} ---")
            print(f"  Proposed (Gemini):     {result['proposed'][0]:.2f} - {result['proposed'][1]:.2f} ({result['proposed'][1]-result['proposed'][0]:.1f}s)")
            print(f"  Word-snapped (current): {result['word_snapped'][0]:.2f} - {result['word_snapped'][1]:.2f} ({result['word_snapped'][1]-result['word_snapped'][0]:.1f}s)")
            print(f"  Sentence-snapped (new): {result['sentence_snapped'][0]:.2f} - {result['sentence_snapped'][1]:.2f} ({result['new_duration']:.1f}s)")
            print(f"  Start shift: {result['start_shift']:+.2f}s ({result['start_type']})")
            print(f"  End shift:   {result['end_shift']:+.2f}s ({result['end_type']})")
            print(f"  Start on boundary: {result['start_on_boundary']} ({result['start_boundary_detail']})")
            print(f"  End on boundary:   {result['end_on_boundary']} ({result['end_boundary_detail']})")
            print(f"  First 8 words: {result['first_8_words'][:120]}...")
            print(f"  Last 8 words:  ...{result['last_8_words'][-120:]}")

        # Summary
        total_boundaries = len(results) * 2
        on_boundary = sum(1 for r in results if r["start_on_boundary"]) + sum(1 for r in results if r["end_on_boundary"])
        pct_on_boundary = on_boundary / total_boundaries * 100

        shifts = [abs(r["start_shift"]) for r in results] + [abs(r["end_shift"]) for r in results]
        median_shift = sorted(shifts)[len(shifts)//2]
        max_shift = max(shifts)

        no_boundary_count = sum(1 for r in results if r["start_type"] == "no_boundary_in_range") + \
                            sum(1 for r in results if r["end_type"] == "no_boundary_in_range")

        print(f"\n--- SUMMARY for BOUNDARY_SNAP_SECONDS={snap_seconds} ---")
        print(f"  Boundaries on sentence/pause: {on_boundary}/{total_boundaries} ({pct_on_boundary:.1f}%)")
        print(f"  Median absolute shift: {median_shift:.2f}s")
        print(f"  Max absolute shift: {max_shift:.2f}s")
        print(f"  Clips within duration bounds: {sum(1 for r in results if min_dur <= r['new_duration'] <= max_dur)}/{len(results)}")
        print(f"  'no_boundary_in_range' count: {no_boundary_count}")

        # Success bar check
        print(f"\n  SUCCESS BAR:")
        print(f"    >=90% boundaries on boundary: {'PASS' if pct_on_boundary >= 90 else 'FAIL'} ({pct_on_boundary:.1f}%)")
        print(f"    All clips within min/max duration: {'PASS' if all(min_dur <= r['new_duration'] <= max_dur for r in results) else 'FAIL'}")
        print(f"    Median shift <= 3s: {'PASS' if median_shift <= 3 else 'FAIL'} ({median_shift:.2f}s)")
        print(f"    Max shift <= 8s: {'PASS' if max_shift <= 8 else 'FAIL'} ({max_shift:.2f}s)")
        print(f"    No 'no_boundary_in_range': {'PASS' if no_boundary_count == 0 else 'FAIL'} ({no_boundary_count})")


if __name__ == "__main__":
    main()