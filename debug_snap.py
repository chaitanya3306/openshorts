#!/usr/bin/env python3
"""Debug the current snap behavior."""
import sys
sys.path.insert(0, r"C:\Users\shimp\OneDrive\Desktop\openshorts")

from boundary_snap import snap_clip_to_sentence_boundaries, find_sentence_boundaries


def _word(w, s, e):
    return {"w": w, "s": s, "e": e}


words = [
    _word("Hello", 0.0, 0.5),
    _word("world", 0.5, 1.0),
    _word(".", 1.0, 1.2),
    _word("How", 1.7, 2.0),      # 0.5s gap after "."
    _word("are", 2.0, 2.3),
    _word("you", 2.3, 2.6),
    _word(".", 2.6, 2.8),
    _word("Good", 3.3, 3.6),     # 0.5s gap after "."
    _word("bye", 3.6, 3.9),
    _word(".", 3.9, 4.0),
]

sentence_ends, sentence_starts = find_sentence_boundaries(words, 0.4)
print("Sentence ends:", sentence_ends)
print("Sentence starts:", sentence_starts)

# Pause boundaries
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

# Test start snap at 2.0
print("\n=== Start snap at 2.0 (inside 'How') ===")
start, end = 2.0, 4.0
s, e, st, et = snap_clip_to_sentence_boundaries(start, end, words, 10.0, 1.0, 60.0, 5.0)
print(f"Input: ({start}, {end})")
print(f"Output: ({s}, {e}) types: ({st}, {et})")
print(f"Shift: start={s-start:+.3f}, end={e-end:+.3f}")

# What boundary is at 1.2? sentence_end
# Next word "How" starts at 1.7
# With tail_pad=0.25: 1.2 + 0.25 = 1.45
# This should be the candidate for sentence_end (earlier)
# But sentence_start at 1.7 gives candidate = 1.7 - 0.1 = 1.6
# Shift for 1.45 = 2.0 - 1.45 = 0.55
# Shift for 1.6 = 2.0 - 1.6 = 0.4
# So sentence_start wins with smaller shift!

print("\n=== End snap at 2.5 (inside 'are') ===")
start, end = 1.5, 2.5
s, e, st, et = snap_clip_to_sentence_boundaries(start, end, words, 10.0, 1.0, 60.0, 5.0)
print(f"Input: ({start}, {end})")
print(f"Output: ({s}, {e}) types: ({st}, {et})")
print(f"Shift: start={s-start:+.3f}, end={e-end:+.3f}")

# Boundary at 2.8 (sentence_end ".")
# Boundary at 3.3 (sentence_start "Good")
# For end=2.5, later candidates:
#   sentence_end >= 2.5: 2.8, 4.0
#   sentence_start >= 2.5: 3.3
#   pause_end >= 2.5: none
#   pause_start >= 2.5: none
# Earlier candidates:
#   sentence_end < 2.5: 1.2
#   sentence_start < 2.5: 0.0, 1.7
#   pause_end < 2.5: none
#   pause_start < 2.5: none

# For sentence_end 2.8 (later): candidate = 2.8 + 0.25 = 3.05, shift = 3.05 - 2.5 = 0.55
# For sentence_start 3.3 (later): candidate = 3.3 - 0.1 = 3.2, shift = 3.2 - 2.5 = 0.7
# For sentence_end 1.2 (earlier): candidate = 1.2 + 0.25 = 1.45, shift = 2.5 - 1.45 = 1.05 (too big)
# For sentence_start 1.7 (earlier): candidate = 1.7 - 0.1 = 1.6, shift = 2.5 - 1.6 = 0.9
# So sentence_end 2.8 wins (shift 0.55) -> candidate 3.05

# Check if 3.05 is inside "Good" [3.3, 3.6] - NO, it's before
# But is it inside "are" [2.0, 2.3]? NO, it's after
# Wait, "you" ends at 2.6, "Good" starts at 3.3 - gap 0.7s
# 3.05 is in the gap! Good.

# But the test expected sentence_start, got sentence_end
# Let me check the actual behavior
print("\n=== Detailed candidate trace ===")
# Let me trace what candidates are generated for end=2.5

# End candidates generation:
# Later: sentence_ends >= end -> 2.8, 4.0
# Later: pause_ends >= end -> none
# Later: sentence_starts >= end -> 3.3
# Later: pause_starts >= end -> none
# Earlier: sentence_ends < end -> 1.2
# Earlier: pause_ends < end -> none
# Earlier: sentence_starts < end -> 0.0, 1.7
# Earlier: pause_starts < end -> none

# For sentence_end 2.8 (is_later=True): add_end_candidate(2.8, "sentence_end", True)
#   shift = 2.8 - 2.5 = 0.3 <= 5.0
#   btype in ("sentence_end", "pause_end"): candidate = min(10, 2.8 + 0.25) = 3.05
# For sentence_start 3.3 (is_later=True): add_end_candidate(3.3, "sentence_start", True)
#   shift = 3.3 - 2.5 = 0.8 <= 5.0
#   btype NOT in ("sentence_end", "pause_end"): candidate = max(0, 3.3 - 0.1) = 3.2
# For sentence_end 1.2 (is_later=False): add_end_candidate(1.2, "sentence_end", False)
#   shift = 2.5 - 1.2 = 1.3 <= 5.0
#   btype in ("sentence_end", "pause_end"): candidate = min(10, 1.2 + 0.25) = 1.45
# For sentence_start 1.7 (is_later=False): add_end_candidate(1.7, "sentence_start", False)
#   shift = 2.5 - 1.7 = 0.8 <= 5.0
#   btype NOT in ("sentence_end", "pause_end"): candidate = max(0, 1.7 - 0.1) = 1.6
# For sentence_start 0.0 (is_later=False): add_end_candidate(0.0, "sentence_start", False)
#   shift = 2.5 - 0.0 = 2.5 <= 5.0
#   candidate = max(0, 0.0 - 0.1) = 0.0

# Candidates sorted by abs(shift):
# (3.05, 0.3, "sentence_end")
# (3.2, 0.8, "sentence_start")
# (1.6, 0.8, "sentence_start")
# (1.45, 1.3, "sentence_end")
# (0.0, 2.5, "sentence_start")

# First valid: 3.05, shift 0.3, type "sentence_end"
# Check duration: 3.05 - 1.5 = 1.55 >= 1.0 -> VALID!
# So it picks sentence_end with candidate 3.05

print("End candidates that would be generated:")
print("  sentence_end 2.8 (later): candidate=3.05, shift=0.3")
print("  sentence_start 3.3 (later): candidate=3.2, shift=0.8")
print("  sentence_end 1.2 (earlier): candidate=1.45, shift=1.3")
print("  sentence_start 1.7 (earlier): candidate=1.6, shift=0.9")
print("  sentence_start 0.0 (earlier): candidate=0.0, shift=2.5")

# The bug is: for END boundary, sentence_end with +tail_pad places cut at 3.05
# This is in the GAP between "you" (ends 2.6) and "Good" (starts 3.3) - OK
# But the test expected sentence_start because it thought end should snap to sentence_start

# Wait, the test says "end snapping to a sentence start" - but the algorithm picks
# the SMALLEST shift, which is sentence_end at 2.8 with shift 0.3
# This is CORRECT behavior! The test expectation was wrong.

print("\n=== Now test start at 2.0 ===")
# Start=2.0
# Earlier: sentence_starts <= 2.0: 0.0, 1.7
# Earlier: pause_starts <= 2.0: none
# Earlier: sentence_ends <= 2.0: 1.2
# Earlier: pause_ends <= 2.0: none
# Later: sentence_starts > 2.0: 3.3
# Later: pause_starts > 2.0: none
# Later: sentence_ends > 2.0: 2.8, 4.0
# Later: pause_ends > 2.0: none

# For sentence_start 1.7 (earlier): add_start_candidate(1.7, "sentence_start", True)
#   shift = 2.0 - 1.7 = 0.3
#   candidate = max(0, 1.7 - 0.1) = 1.6
# For sentence_end 1.2 (earlier): add_start_candidate(1.2, "sentence_end", True)
#   shift = 2.0 - 1.2 = 0.8
#   candidate = min(10, 1.2 + 0.25) = 1.45
# For sentence_start 0.0 (earlier): candidate = max(0, 0.0 - 0.1) = 0.0, shift=2.0
# For sentence_end 2.8 (later): add_start_candidate(2.8, "sentence_end", False)
#   shift = 2.8 - 2.0 = 0.8
#   candidate = min(10, 2.8 + 0.25) = 3.05
# For sentence_start 3.3 (later): candidate = max(0, 3.3 - 0.1) = 3.2, shift=1.3
# For sentence_end 4.0 (later): candidate = 4.25, shift=2.0

# Sorted by abs(shift):
# (1.6, 0.3, "sentence_start")
# (1.45, 0.8, "sentence_end")
# (3.05, 0.8, "sentence_end")
# (3.2, 1.3, "sentence_start")
# (0.0, 2.0, "sentence_start")
# (4.25, 2.0, "sentence_end")

# First: 1.6, shift 0.3, "sentence_start" - duration 3.05-1.6=1.45 >= 1.0 -> VALID
# So it picks sentence_start at 1.6!

# But the test expected sentence_end!
# And 1.6 is BEFORE "How" starts at 1.7 - that's in the GAP. Good.

print("Start candidates:")
print("  sentence_start 1.7 (earlier): candidate=1.6, shift=0.3")
print("  sentence_end 1.2 (earlier): candidate=1.45, shift=0.8")
print("  sentence_end 2.8 (later): candidate=3.05, shift=0.8")
print("  sentence_start 3.3 (later): candidate=3.2, shift=1.3")

# So the current algorithm actually picks sentence_start for start boundary
# and sentence_end for end boundary - which is reasonable!
# The bug might be elsewhere - let me check the continuous words case