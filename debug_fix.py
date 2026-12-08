#!/usr/bin/env python3
"""Debug the fix."""
import sys
import random
sys.path.insert(0, r"C:\Users\shimp\OneDrive\Desktop\openshorts")

from boundary_snap import snap_clip_to_sentence_boundaries, _collect_boundary_gaps


def _word(w, s, e):
    return {"w": w, "s": s, "e": e}


def make_sentence_words():
    return [
        _word("Hello", 0.0, 0.5),
        _word("world", 0.5, 1.0),
        _word(".", 1.0, 1.2),
        _word("How", 1.7, 2.0),
        _word("are", 2.0, 2.3),
        _word("you", 2.3, 2.6),
        _word(".", 2.6, 2.8),
        _word("Good", 3.3, 3.6),
        _word("bye", 3.6, 3.9),
        _word(".", 3.9, 4.0),
    ]


words = make_sentence_words()
gaps = _collect_boundary_gaps(words, 0.4)
print("Gaps:", gaps)

# Test a specific case that might fail
random.seed(42)
for _ in range(20):
    start = random.uniform(0, 8)
    end = start + random.uniform(1, min(5, 10 - start))

    s, e, st, et = snap_clip_to_sentence_boundaries(
        start, end, words, 10.0, 2.0, 5.0, 5.0
    )

    # Check cuts inside words
    for w in words:
        if w["s"] < s < w["e"]:
            print(f"FAIL: start={start:.3f}->s={s:.3f} inside '{w['w']}' [{w['s']:.1f}, {w['e']:.1f}]")
        if w["s"] < e < w["e"]:
            print(f"FAIL: end={end:.3f}->e={e:.3f} inside '{w['w']}' [{w['s']:.1f}, {w['e']:.1f}]")

# Let's trace one specific case
print("\n=== Tracing start=0.8, end=3.0 ===")
start, end = 0.8, 3.0
s, e, st, et = snap_clip_to_sentence_boundaries(start, end, words, 10.0, 2.0, 5.0, 5.0)
print(f"Result: ({s}, {e}) types: ({st}, {et})")

# Manual trace of candidates
print("\nStart candidates:")
for gap_start, gap_end, btype in gaps:
    candidate = max(gap_start, gap_end - 0.1)
    candidate = min(candidate, 10.0)
    shift = start - candidate if candidate <= start else candidate - start
    print(f"  Gap ({gap_start:.1f}, {gap_end:.1f}) type={btype}: candidate={candidate:.3f}, shift={shift:.3f}, abs={abs(shift):.3f}")

print("\nEnd candidates:")
for gap_start, gap_end, btype in gaps:
    candidate = min(gap_end, gap_start + 0.25)
    candidate = max(candidate, 0.0)
    shift = candidate - end if candidate >= end else end - candidate
    print(f"  Gap ({gap_start:.1f}, {gap_end:.1f}) type={btype}: candidate={candidate:.3f}, shift={shift:.3f}, abs={abs(shift):.3f}")