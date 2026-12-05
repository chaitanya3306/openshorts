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
            "proposed_start": clip_data["proposed"][0],
            "proposed_end": clip_data["proposed"][1],
            "start": clip_data["start"],      # word-snapped (baseline)
            "end": clip_data["end"],          # word-snapped (baseline)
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
    print(f"\n{'='*110}")
    print(f"{label}")
    print(f"{'='*110}")
    print(f"{'#':>2}  {'Title':<38}  {'Start':>7}  {'End':>7}  {'Dur':>6}  {'S_OK':>5}  {'E_OK':>5}  {'CutS':>5}  {'CutE':>5}  {'LeadSil':>7}  {'TrailSil':>7}")
    print(f"{'-'*110}")
    for r in results:
        print(f"{r['index']:>2}  {r['title'][:38]:<38}  {r['start']:>7.2f}  {r['end']:>7.2f}  {r['end']-r['start']:>6.1f}  "
              f"{str(r['start_ok']):>5}  {str(r['end_ok']):>5}  "
              f"{str(r['cut_inside_word_start']):>5}  {str(r['cut_inside_word_end']):>5}  "
              f"{r['leading_silence']:>7.3f}  {r['trailing_silence']:>7.3f}")
    print(f"{'-'*110}")
    total_boundaries = len(results) * 2
    ok_count = sum(1 for r in results if r["start_ok"]) + sum(1 for r in results if r["end_ok"])
    print(f"Boundaries verified OK: {ok_count}/{total_boundaries} ({ok_count/total_boundaries*100:.1f}%)")
    print(f"Cut inside word (start): {sum(1 for r in results if r['cut_inside_word_start'])}/{len(results)}")
    print(f"Cut inside word (end):   {sum(1 for r in results if r['cut_inside_word_end'])}/{len(results)}")
    return ok_count, total_boundaries


def compute_shifts(baseline_results, snapped_results):
    """Compute absolute shifts from baseline to snapped."""
    shifts = []
    for b, s in zip(baseline_results, snapped_results):
        shifts.append(abs(s["start"] - b["start"]))
        shifts.append(abs(s["end"] - b["end"]))
    return shifts


def main():
    metadata_path = r"C:\openshorts_benchmark\runs\baseline_v1\01\01_metadata.json"
    words = load_words(metadata_path)
    clips = load_baseline_clips(metadata_path)

    # Baseline clips (word-snapped)
    baseline_results = []
    for clip in clips:
        v = verify_clip(words, clip["start"], clip["end"])
        v.update({"index": clip["index"], "title": clip["title"], "start": clip["start"], "end": clip["end"]})
        baseline_results.append(v)

    print_table(baseline_results, "BASELINE CLIPS (word-snapped from metadata)")

    # Snapped clips at BOUNDARY_SNAP_SECONDS=8
    snapped_8 = [
        {"index": 1, "title": "Why I Don't Use Pomodoro", "start": 84.15, "end": 127.88},
        {"index": 2, "title": "Stop Wasting Time Planning in the Morning", "start": 204.86, "end": 256.15},
        {"index": 3, "title": "Stop Taking Breaks Until You Do This", "start": 271.03, "end": 312.89},
        {"index": 4, "title": "Kill Your Phone Addiction While Studying", "start": 329.82, "end": 376.44},
        {"index": 5, "title": "The Reward System That Actually Works", "start": 388.24, "end": 432.28},
        {"index": 6, "title": "Stop Lowering Your Own Standards", "start": 451.17, "end": 500.35},
    ]
    snapped_8_results = []
    for clip in snapped_8:
        v = verify_clip(words, clip["start"], clip["end"])
        v.update(clip)
        snapped_8_results.append(v)

    print_table(snapped_8_results, "SNAPPED CLIPS (BOUNDARY_SNAP_SECONDS=8)")

    # Snapped clips at BOUNDARY_SNAP_SECONDS=4
    snapped_4 = [
        {"index": 1, "title": "Why I Don't Use Pomodoro", "start": 84.15, "end": 127.88},
        {"index": 2, "title": "Stop Wasting Time Planning in the Morning", "start": 204.86, "end": 248.40},
        {"index": 3, "title": "Stop Taking Breaks Until You Do This", "start": 271.03, "end": 308.24},
        {"index": 4, "title": "Kill Your Phone Addiction While Studying", "start": 329.82, "end": 376.44},
        {"index": 5, "title": "The Reward System That Actually Works", "start": 388.24, "end": 432.28},
        {"index": 6, "title": "Stop Lowering Your Own Standards", "start": 451.17, "end": 500.35},
    ]
    snapped_4_results = []
    for clip in snapped_4:
        v = verify_clip(words, clip["start"], clip["end"])
        v.update(clip)
        snapped_4_results.append(v)

    print_table(snapped_4_results, "SNAPPED CLIPS (BOUNDARY_SNAP_SECONDS=4)")

    # First/last 8 words detail for snapped_8
    print("\n\n=== FIRST/LAST 8 WORDS DETAIL (BOUNDARY_SNAP_SECONDS=8) ===")
    for r in snapped_8_results:
        print(f"\nClip {r['index']}: {r['title']}")
        print(f"  First 8: {r['first_8']}")
        print(f"  Last 8:  {r['last_8']}")

    # Shift metrics
    shifts_8 = compute_shifts(baseline_results, snapped_8_results)
    shifts_4 = compute_shifts(baseline_results, snapped_4_results)

    shifts_8_sorted = sorted(shifts_8)
    shifts_4_sorted = sorted(shifts_4)
    median_8 = shifts_8_sorted[len(shifts_8_sorted)//2]
    median_4 = shifts_4_sorted[len(shifts_4_sorted)//2]
    max_8 = max(shifts_8)
    max_4 = max(shifts_4)

    print(f"\n\n=== SHIFT METRICS (vs baseline word-snapped) ===")
    print(f"BOUNDARY_SNAP_SECONDS=8: median={median_8:.2f}s, max={max_8:.2f}s, shifts={', '.join(f'{x:.2f}' for x in shifts_8)}")
    print(f"BOUNDARY_SNAP_SECONDS=4: median={median_4:.2f}s, max={max_4:.2f}s, shifts={', '.join(f'{x:.2f}' for x in shifts_4)}")

    # Duration check
    min_dur, max_dur = 15.0, 60.0
    dur_ok_8 = all(min_dur <= r["end"] - r["start"] <= max_dur for r in snapped_8_results)
    dur_ok_4 = all(min_dur <= r["end"] - r["start"] <= max_dur for r in snapped_4_results)
    print(f"\nAll clips within 15-60s: 8s={dur_ok_8}, 4s={dur_ok_4}")

    # Success bar summary (4 criteria)
    print(f"\n\n=== SUCCESS BAR (4 CRITERIA) ===")
    for label, results, shifts, dur_ok in [
        ("Baseline", baseline_results, None, True),
        ("Snap 8s", snapped_8_results, shifts_8, dur_ok_8),
        ("Snap 4s", snapped_4_results, shifts_4, dur_ok_4),
    ]:
        ok, total = sum(1 for r in results if r["start_ok"]) + sum(1 for r in results if r["end_ok"]), len(results) * 2
        pct = ok / total * 100
        c1 = pct >= 90
        c2 = dur_ok
        if shifts:
            c3 = (sorted(shifts)[len(shifts)//2]) <= 3.0
            c4 = max(shifts) <= 8.0
        else:
            c3 = c4 = True
        print(f"\n{label}:")
        print(f"  C1: >=90% boundaries verified: {'PASS' if c1 else 'FAIL'} ({pct:.1f}%)")
        print(f"  C2: All clips 15-60s: {'PASS' if c2 else 'FAIL'}")
        print(f"  C3: Median shift <= 3s: {'PASS' if c3 else 'FAIL'} ({median_8 if label=='Snap 8s' else median_4:.2f}s)" if shifts else f"  C3: Median shift <= 3s: N/A")
        print(f"  C4: Max shift <= 8s: {'PASS' if c4 else 'FAIL'} ({max_8 if label=='Snap 8s' else max_4:.2f}s)" if shifts else f"  C4: Max shift <= 8s: N/A")
        overall = "PASS" if (c1 and c2 and c3 and c4) else "FAIL"
        print(f"  OVERALL: {overall}")


if __name__ == "__main__":
    main()