#!/usr/bin/env python3
"""
Independent clip boundary verifier — does NOT import boundary_snap.

For each clip (start, end) and the word list, reports:
- first 8 and last 8 words of the clip
- start_ok: first word follows a sentence-ending word (.?!) or a gap >= 0.4s
- end_ok: last word ends with .?! or is followed by a gap >= 0.4s
- cut_inside_word: cut time falls inside a word's [s, e] interval
- leading and trailing silence in seconds
"""
import json
import sys
import os
import argparse


def load_words(metadata_path):
    """Load full word list from metadata."""
    with open(metadata_path) as f:
        data = json.load(f)
    words = []
    for seg in data["transcript"]["segments"]:
        for w in seg.get("words", []):
            words.append({"w": w["word"], "s": w["start"], "e": w["end"]})
    return words


def load_clips(metadata_path, use_proposed=False):
    """Load clips from metadata.

    Args:
        metadata_path: Path to metadata JSON
        use_proposed: If True, use Gemini 'proposed' times. If False, use final 'start'/'end' times.
    """
    with open(metadata_path) as f:
        data = json.load(f)
    clips = []
    for clip_data in data["shorts"]:
        if use_proposed:
            start, end = clip_data["proposed"]
        else:
            start, end = clip_data["start"], clip_data["end"]
        clips.append({
            "index": clip_data.get("index", len(clips) + 1),
            "title": clip_data["video_title_for_youtube_short"],
            "start": start,
            "end": end,
        })
    clips.sort(key=lambda c: c["start"])
    for i, c in enumerate(clips):
        c["index"] = i + 1
    return clips


def verify_clip(words, start, end, min_gap=0.4):
    """Verify a single clip's boundaries."""
    # Find words inside the clip
    clip_words = [w for w in words if start <= w["s"] < end]
    if not clip_words:
        return {
            "first_8": "", "last_8": "",
            "start_ok": False, "end_ok": False,
            "cut_inside_word_start": False, "cut_inside_word_end": False,
            "leading_silence": 0.0, "trailing_silence": 0.0,
            "start_word_idx": -1, "end_word_idx": -1,
        }

    first_idx = words.index(clip_words[0])
    last_idx = words.index(clip_words[-1])

    # First 8 and last 8 words
    first_8 = " ".join(w["w"].strip() for w in clip_words[:8])
    last_8 = " ".join(w["w"].strip() for w in clip_words[-8:])

    # start_ok: first word follows sentence end (.?!) OR gap >= min_gap from previous
    start_ok = False
    if first_idx == 0:
        start_ok = True  # First word of transcript
    else:
        prev_word = words[first_idx - 1]
        curr_word = words[first_idx]
        gap = curr_word["s"] - prev_word["e"]
        prev_text = prev_word["w"].strip()
        if prev_text.endswith(".") or prev_text.endswith("?") or prev_text.endswith("!"):
            start_ok = True
        elif gap >= min_gap:
            start_ok = True

    # end_ok: last word ends with .?! OR followed by gap >= min_gap
    end_ok = False
    last_word = words[last_idx]
    last_text = last_word["w"].strip()
    if last_text.endswith(".") or last_text.endswith("?") or last_text.endswith("!"):
        end_ok = True
    elif last_idx + 1 < len(words):
        next_word = words[last_idx + 1]
        gap = next_word["s"] - last_word["e"]
        if gap >= min_gap:
            end_ok = True

    # cut_inside_word: cut time falls strictly inside a word's [s, e]
    cut_inside_word_start = False
    cut_inside_word_end = False
    if 0 <= first_idx < len(words):
        w = words[first_idx]
        if w["s"] < start < w["e"]:
            cut_inside_word_start = True
    if 0 <= last_idx < len(words):
        w = words[last_idx]
        if w["s"] < end < w["e"]:
            cut_inside_word_end = True

    # Leading silence: gap before first word
    leading_silence = 0.0
    if first_idx > 0:
        leading_silence = words[first_idx]["s"] - words[first_idx - 1]["e"]

    # Trailing silence: gap after last word
    trailing_silence = 0.0
    if last_idx + 1 < len(words):
        trailing_silence = words[last_idx + 1]["s"] - words[last_idx]["e"]

    return {
        "first_8": first_8,
        "last_8": last_8,
        "start_ok": start_ok,
        "end_ok": end_ok,
        "cut_inside_word_start": cut_inside_word_start,
        "cut_inside_word_end": cut_inside_word_end,
        "leading_silence": round(leading_silence, 3),
        "trailing_silence": round(trailing_silence, 3),
        "start_word_idx": first_idx,
        "end_word_idx": last_idx,
    }


def print_table(results, label):
    """Print verification results as a table."""
    print(f"\n{'='*120}")
    print(f"{label}")
    print(f"{'='*120}")
    print(f"{'#':>2}  {'Title':<42}  {'Start':>7}  {'End':>7}  {'Dur':>6}  {'S_OK':>5}  {'E_OK':>5}  {'CutS':>5}  {'CutE':>5}  {'LeadSil':>7}  {'TrailSil':>7}")
    print(f"{'-'*120}")
    for r in results:
        print(f"{r['index']:>2}  {r['title'][:42]:<42}  {r['start']:>7.2f}  {r['end']:>7.2f}  {r['end']-r['start']:>6.1f}  "
              f"{str(r['start_ok']):>5}  {str(r['end_ok']):>5}  "
              f"{str(r['cut_inside_word_start']):>5}  {str(r['cut_inside_word_end']):>5}  "
              f"{r['leading_silence']:>7.3f}  {r['trailing_silence']:>7.3f}")
    print(f"{'-'*120}")
    total_boundaries = len(results) * 2
    ok_count = sum(1 for r in results if r["start_ok"]) + sum(1 for r in results if r["end_ok"])
    pct = ok_count / total_boundaries * 100
    print(f"Boundaries verified OK: {ok_count}/{total_boundaries} ({pct:.1f}%)")
    print(f"Cut inside word (start): {sum(1 for r in results if r['cut_inside_word_start'])}/{len(results)}")
    print(f"Cut inside word (end):   {sum(1 for r in results if r['cut_inside_word_end'])}/{len(results)}")
    return ok_count, total_boundaries, pct


def compute_shifts(proposed_results, final_results):
    """Compute absolute shifts from proposed to final."""
    shifts = []
    for p, f in zip(proposed_results, final_results):
        shifts.append(abs(f["start"] - p["start"]))
        shifts.append(abs(f["end"] - p["end"]))
    return shifts


def print_detail(results, label):
    """Print first/last 8 words detail."""
    print(f"\n\n=== FIRST/LAST 8 WORDS DETAIL ({label}) ===")
    for r in results:
        print(f"\nClip {r['index']}: {r['title']}")
        print(f"  First 8: {r['first_8']}")
        print(f"  Last 8:  {r['last_8']}")


def check_success_criteria(label, results, shifts, dur_ok):
    """Check the 4 success criteria."""
    ok, total = sum(1 for r in results if r["start_ok"]) + sum(1 for r in results if r["end_ok"]), len(results) * 2
    pct = ok / total * 100
    c1 = pct >= 90
    c2 = dur_ok
    if shifts:
        shifts_sorted = sorted(shifts)
        median = shifts_sorted[len(shifts_sorted)//2]
        max_shift = max(shifts)
        c3 = median <= 3.0
        c4 = max_shift <= 8.0
    else:
        median = max_shift = 0.0
        c3 = c4 = True

    print(f"\n{label}:")
    print(f"  C1: >=90% boundaries verified: {'PASS' if c1 else 'FAIL'} ({pct:.1f}%)")
    print(f"  C2: All clips 15-60s: {'PASS' if c2 else 'FAIL'}")
    if shifts:
        print(f"  C3: Median shift <= 3s: {'PASS' if c3 else 'FAIL'} ({median:.2f}s)")
        print(f"  C4: Max shift <= 8s: {'PASS' if c4 else 'FAIL'} ({max_shift:.2f}s)")
    else:
        print(f"  C3: Median shift <= 3s: N/A")
        print(f"  C4: Max shift <= 8s: N/A")
    overall = "PASS" if (c1 and c2 and c3 and c4) else "FAIL"
    print(f"  OVERALL: {overall}")
    return overall == "PASS", pct, shifts


def main():
    parser = argparse.ArgumentParser(description="Verify clip boundaries against transcript")
    parser.add_argument("metadata_path", help="Path to metadata JSON file")
    parser.add_argument("--min-gap", type=float, default=0.4, help="Minimum gap for pause boundary (default: 0.4)")
    args = parser.parse_args()

    metadata_path = args.metadata_path
    min_gap = args.min_gap

    words = load_words(metadata_path)

    # Load proposed (raw Gemini) clips
    proposed_clips = load_clips(metadata_path, use_proposed=True)
    proposed_results = []
    for clip in proposed_clips:
        v = verify_clip(words, clip["start"], clip["end"], min_gap)
        v.update(clip)
        proposed_results.append(v)

    # Load final (snapped) clips
    final_clips = load_clips(metadata_path, use_proposed=False)
    final_results = []
    for clip in final_clips:
        v = verify_clip(words, clip["start"], clip["end"], min_gap)
        v.update(clip)
        final_results.append(v)

    print(f"Metadata: {metadata_path}")
    print(f"Words: {len(words)}")
    print(f"Clips: {len(proposed_clips)}")
    print(f"Min gap for pause boundary: {min_gap}s")

    # Proposed clips table
    print_table(proposed_results, "PROPOSED CLIPS (raw Gemini times)")

    # Final clips table
    print_table(final_results, "FINAL CLIPS (after boundary snap)")

    # Detail for final clips
    print_detail(final_results, "FINAL")

    # Shift metrics: proposed -> final
    shifts = compute_shifts(proposed_results, final_results)
    shifts_sorted = sorted(shifts)
    median = shifts_sorted[len(shifts_sorted)//2]
    max_shift = max(shifts)

    print(f"\n\n=== SHIFT METRICS (proposed -> final) ===")
    print(f"Shifts: {', '.join(f'{x:.2f}' for x in shifts)}")
    print(f"Median shift: {median:.2f}s")
    print(f"Max shift: {max_shift:.2f}s")

    # Duration check on final clips
    min_dur, max_dur = 15.0, 60.0
    dur_ok = all(min_dur <= r["end"] - r["start"] <= max_dur for r in final_results)
    print(f"\nAll clips within 15-60s: {dur_ok}")

    # Success criteria for final clips (shifts measured proposed->final)
    print(f"\n\n=== SUCCESS BAR (4 CRITERIA) ===")
    print("Shifts measured from proposed (Gemini) -> final (snapped)")
    overall_pass, pct, _ = check_success_criteria("FINAL", final_results, shifts, dur_ok)

    # Also show proposed criteria (no shifts)
    print(f"\n\n=== PROPOSED BASELINE (no snapping) ===")
    check_success_criteria("PROPOSED", proposed_results, None, True)

    # Summary
    print(f"\n\n=== SUMMARY ===")
    print(f"Proposed boundaries verified: {sum(1 for r in proposed_results if r['start_ok']) + sum(1 for r in proposed_results if r['end_ok'])}/{len(proposed_results)*2} ({(sum(1 for r in proposed_results if r['start_ok']) + sum(1 for r in proposed_results if r['end_ok']))/len(proposed_results)/2*100:.1f}%)")
    print(f"Final boundaries verified:   {sum(1 for r in final_results if r['start_ok']) + sum(1 for r in final_results if r['end_ok'])}/{len(final_results)*2} ({(sum(1 for r in final_results if r['start_ok']) + sum(1 for r in final_results if r['end_ok']))/len(final_results)/2*100:.1f}%)")
    print(f"Proposed -> Final shifts: median={median:.2f}s, max={max_shift:.2f}s")
    print(f"Duration 15-60s: {dur_ok}")
    print(f"Overall: {'PASS' if overall_pass else 'FAIL'}")


if __name__ == "__main__":
    main()