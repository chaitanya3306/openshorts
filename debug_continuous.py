#!/usr/bin/env python3
"""Debug continuous speech case - the actual bug."""
import sys
sys.path.insert(0, r"C:\Users\shimp\OneDrive\Desktop\openshorts")

from boundary_snap import snap_clip_to_sentence_boundaries, find_sentence_boundaries


def _word(w, s, e):
    return {"w": w, "s": s, "e": e}


# Continuous speech with sentence end but NO gap
# "Hello world.How are you."
words = [
    _word("Hello", 0.0, 0.5),
    _word("world", 0.5, 1.0),
    _word(".", 1.0, 1.2),     # sentence end
    _word("How", 1.2, 1.5),   # NO GAP - starts immediately after "."
    _word("are", 1.5, 1.8),
    _word("you", 1.8, 2.1),
    _word(".", 2.1, 2.3),     # sentence end
    _word("Good", 2.3, 2.6),  # NO GAP
    _word("bye", 2.6, 2.9),
    _word(".", 2.9, 3.1),
]

sentence_ends, sentence_starts = find_sentence_boundaries(words, 0.4)
print("Sentence ends:", sentence_ends)
print("Sentence starts:", sentence_starts)

# Pause boundaries - should be NONE since no gaps >= 0.4
pause_starts = []
pause_ends = []
for i in range(len(words) - 1):
    w1, w2 = words[i], words[i + 1]
    gap = w2["s"] - w1["e"]
    if gap >= 0.4:
        pause_ends.append(w1["e"])
        pause_starts.append(w2["s"])
print("Pause ends:", pause_ends)
print("Pause starts:", pause_starts)

# Test start at 1.3 (inside "How")
print("\n=== Start snap at 1.3 (inside 'How', right after '.') ===")
start, end = 1.3, 3.0
s, e, st, et = snap_clip_to_sentence_boundaries(start, end, words, 10.0, 1.0, 60.0, 5.0)
print(f"Input: ({start}, {end})")
print(f"Output: ({s}, {e}) types: ({st}, {et})")

# The sentence end is at 1.2 (end of ".")
# Next word "How" starts at 1.2 (NO GAP)
# Current code: for sentence_end earlier, candidate = t + tail_pad = 1.2 + 0.25 = 1.45
# But "How" is [1.2, 1.5] - so 1.45 is INSIDE "How"!
# This is the BUG!

# Also check end at 1.6 (inside "are")
print("\n=== End snap at 1.6 (inside 'are') ===")
start, end = 1.0, 1.6
s, e, st, et = snap_clip_to_sentence_boundaries(start, end, words, 10.0, 1.0, 60.0, 5.0)
print(f"Input: ({start}, {end})")
print(f"Output: ({s}, {e}) types: ({st}, {et})")

# The sentence end at 2.1 (end of second ".")
# Next word "Good" starts at 2.3 (gap 0.2 < 0.4, so NOT a pause boundary)
# But sentence_end 2.1 is a boundary because next word "Good" is capitalized
# For end, later candidate: sentence_end 2.1 -> candidate = 2.1 + 0.25 = 2.35
# "Good" is [2.3, 2.6] - so 2.35 is INSIDE "Good"!
# This is also the BUG!

print("\n=== The bug: cuts land inside words when there's no gap ===")
print("For start at sentence_end: candidate = sentence_end_time + tail_pad")
print("  If next word starts immediately, cut lands inside next word")
print("For end at sentence_start: candidate = sentence_start_time - lead_pad")
print("  If prev word ends immediately, cut lands inside prev word")

# What SHOULD happen:
# A boundary is the GAP between w_prev and w_next
# Start cut in gap: max(w_prev.e, w_next.s - lead_pad) -- never after w_next.s
# End cut in gap: min(w_next.s, w_prev.e + tail_pad) -- never inside w_next