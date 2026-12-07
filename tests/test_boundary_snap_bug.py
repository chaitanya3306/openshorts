#!/usr/bin/env python3
"""
Tests that demonstrate the bug: cuts landing inside word intervals.
These should FAIL on current code, PASS after fix.
"""
import os
import sys
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from boundary_snap import (
    snap_clip_to_sentence_boundaries,
    find_sentence_boundaries,
    snap_clip,
    snap_clip_tiered,
)
from clip_selection import snap_clip_to_words


def _word(w, s, e):
    return {"w": w, "s": s, "e": e}


def make_sentence_words():
    """Words with clear sentence boundaries and pauses."""
    return [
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


def make_continuous_words():
    """Words with NO gaps (continuous speech) - tests cut inside word."""
    return [
        _word("The", 0.0, 0.3),
        _word("quick", 0.3, 0.6),
        _word("brown", 0.6, 0.9),
        _word("fox", 0.9, 1.2),
        _word("jumps", 1.2, 1.5),
        _word("over", 1.5, 1.8),
        _word("the", 1.8, 2.1),
        _word("lazy", 2.1, 2.4),
        _word("dog", 2.4, 2.7),
    ]


def make_pause_words():
    """Words with pauses but no punctuation."""
    return [
        _word("Hello", 0.0, 0.5),
        _word("world", 1.0, 1.5),   # 0.5s pause
        _word("how", 2.0, 2.3),
        _word("are", 2.3, 2.5),
        _word("you", 2.5, 2.8),
    ]


def word_snap_random_clip(words, video_duration, min_dur, max_dur):
    """Generate a random clip and word-snap it (simulating pipeline input)."""
    for _ in range(10):
        start = random.uniform(0, video_duration - min_dur)
        end = start + random.uniform(min_dur, min(max_dur, video_duration - start))
        ws, we = snap_clip_to_words(start, end, words, video_duration, min_dur, max_dur)
        if we > ws and we - ws >= min_dur:
            return ws, we
    # Fallback: return a valid word-snapped clip
    return snap_clip_to_words(0.0, min_dur, words, video_duration, min_dur, max_dur)


def test_no_cut_inside_word_property():
    """Property test: for word-snapped clips, sentence snap never puts cut inside a word."""
    words = make_sentence_words()
    video_duration = 10.0
    min_dur, max_dur = 1.0, 60.0

    for _ in range(100):
        # Generate word-snapped clip (realistic pipeline input)
        start, end = word_snap_random_clip(words, video_duration, min_dur, max_dur)

        snapped_start, snapped_end, _, _ = snap_clip_to_sentence_boundaries(
            start, end, words, video_duration, min_dur, max_dur, 5.0
        )

        # Check start cut
        for w in words:
            if w["s"] < snapped_start < w["e"]:
                return False, f"Start cut {snapped_start:.3f} inside word '{w['w']}' [{w['s']:.1f}, {w['e']:.1f}] (input was {start:.3f}-{end:.3f})"

        # Check end cut
        for w in words:
            if w["s"] < snapped_end < w["e"]:
                return False, f"End cut {snapped_end:.3f} inside word '{w['w']}' [{w['s']:.1f}, {w['e']:.1f}] (input was {start:.3f}-{end:.3f})"

    return True, "All 100 word-snapped clips: no cuts inside words after sentence snap"


def test_duration_bounds_property():
    """Property test: duration always stays within min/max."""
    words = make_sentence_words()
    video_duration = 10.0
    min_dur, max_dur = 2.0, 5.0

    for _ in range(100):
        start, end = word_snap_random_clip(words, video_duration, min_dur, max_dur)

        snapped_start, snapped_end, _, _ = snap_clip_to_sentence_boundaries(
            start, end, words, video_duration, min_dur, max_dur, 5.0
        )

        dur = snapped_end - snapped_start
        if dur + 1e-9 < min_dur or dur - 1e-9 > max_dur:
            return False, f"Duration {dur:.3f} outside [{min_dur}, {max_dur}] (input was {start:.3f}-{end:.3f})"

    return True, "All 100 word-snapped clips: duration within bounds"


def test_flag_off_returns_unchanged():
    """Flag off (0 or negative) returns input unchanged."""
    words = make_sentence_words()
    video_duration = 10.0
    min_dur, max_dur = 1.0, 60.0

    for flag in [0.0, -1.0]:
        start, end = 1.5, 4.0
        s, e, st, et = snap_clip_to_sentence_boundaries(
            start, end, words, video_duration, min_dur, max_dur, flag
        )
        if s != start or e != end:
            return False, f"Flag {flag}: expected ({start}, {end}), got ({s}, {e})"

    return True, "Flag off returns unchanged"


def test_start_snap_to_sentence_end_not_inside_next_word():
    """
    Regression test: start snapping to a sentence end must return cut
    at or before next word's start, and after previous word's end.
    """
    words = make_sentence_words()
    video_duration = 10.0
    min_dur, max_dur = 1.0, 60.0

    # Clip starts at 2.0 (inside "How"), sentence end at 1.2 ("."), next word "How" at 1.7
    # Should snap back to gap between "." (ends 1.2) and "How" (starts 1.7)
    # With lead_pad=0.1: cut = max(1.2, 1.7 - 0.1) = max(1.2, 1.6) = 1.6
    # This should be <= next word start (1.7) and >= prev word end (1.2)
    start, end = 2.0, 4.0
    snapped_start, snapped_end, stype, _ = snap_clip_to_sentence_boundaries(
        start, end, words, video_duration, min_dur, max_dur, 5.0
    )

    # Check it snapped to a boundary (sentence_end or sentence_start - both valid)
    if stype not in ("sentence_end", "sentence_start", "pause"):
        return False, f"Expected boundary type, got {stype}"

    # Check cut is NOT inside "How" [1.7, 2.0]
    if 1.7 < snapped_start < 2.0:
        return False, f"Start cut {snapped_start:.3f} inside 'How' [1.7, 2.0]"

    # Check cut is at or before "How" start
    if snapped_start > 1.7:
        return False, f"Start cut {snapped_start:.3f} after 'How' start (1.7)"

    # Check cut is at or after "." end (1.2)
    if snapped_start < 1.2:
        return False, f"Start cut {snapped_start:.3f} before '.' end (1.2)"

    return True, f"Start cut {snapped_start:.3f} correctly in gap [1.2, 1.7]"


def test_end_snap_to_sentence_start_not_inside_prev_word():
    """
    Regression test: end snapping to a sentence boundary must return cut
    at or after previous word's end, and before next word's start.
    """
    words = make_sentence_words()
    video_duration = 10.0
    min_dur, max_dur = 1.0, 60.0

    # Clip ends at 2.5 (inside "are"), nearest boundary is sentence_end at 2.8 ("."),
    # next word "Good" starts at 3.3. Gap is [2.8, 3.3].
    # With tail_pad=0.25: cut = min(3.3, 2.8 + 0.25) = 3.05
    # This should be >= prev word end (2.8) and <= next word start (3.3)
    start, end = 1.5, 2.5
    snapped_start, snapped_end, _, etype = snap_clip_to_sentence_boundaries(
        start, end, words, video_duration, min_dur, max_dur, 5.0
    )

    # Check it snapped to a boundary
    if etype not in ("sentence_end", "sentence_start", "pause"):
        return False, f"Expected boundary type, got {etype}"

    # Check cut is NOT inside "Good" [3.3, 3.6]
    if 3.3 < snapped_end < 3.6:
        return False, f"End cut {snapped_end:.3f} inside 'Good' [3.3, 3.6]"

    # Check cut is at or before "Good" start
    if snapped_end > 3.3:
        return False, f"End cut {snapped_end:.3f} after 'Good' start (3.3)"

    # Check cut is at or after "." end (2.8)
    if snapped_end < 2.8:
        return False, f"End cut {snapped_end:.3f} before '.' end (2.8)"

    return True, f"End cut {snapped_end:.3f} correctly in gap [2.8, 3.3]"


def test_pause_boundary_not_inside_word():
    """Pause boundary (gap >= min_gap) should not land inside words."""
    words = make_pause_words()
    video_duration = 10.0
    min_dur, max_dur = 1.0, 60.0

    # Gap between "world" (ends 1.5) and "how" (starts 2.0) = 0.5s >= 0.4
    # Start at 1.6 (inside "world"), should snap back to gap
    start, end = 1.6, 3.0
    snapped_start, snapped_end, stype, _ = snap_clip_to_sentence_boundaries(
        start, end, words, video_duration, min_dur, max_dur, 5.0
    )

    if stype not in ("pause_end", "pause_start", "pause", "sentence_end", "sentence_start"):
        return False, f"Expected boundary type, got {stype}"

    # Check cut not inside "world" [1.0, 1.5] or "how" [2.0, 2.3]
    for w in words:
        if w["s"] < snapped_start < w["e"]:
            return False, f"Start cut {snapped_start:.3f} inside '{w['w']}' [{w['s']:.1f}, {w['e']:.1f}]"

    return True, f"Pause start cut {snapped_start:.3f} not inside any word"


def test_continuous_speech_no_cut_inside_word():
    """Continuous speech (no gaps >= min_gap): sentence boundaries should not cut inside words."""
    words = make_continuous_words()
    # Add sentence end punctuation but no gaps
    words[2] = _word("fox.", 0.9, 1.2)  # "fox." ends sentence
    words[3] = _word("Jumps", 1.2, 1.5)  # Capitalized, no gap -> sentence start

    video_duration = 5.0
    min_dur, max_dur = 0.5, 60.0

    # Clip starts inside "Jumps" [1.2, 1.5], sentence end at 1.2 ("fox."),
    # next word "Jumps" starts at 1.2 (NO GAP)
    # Should snap to gap [1.2, 1.2] -> cut = max(1.2, 1.2 - 0.1) = 1.2
    # This is exactly at word boundary, not inside
    start, end = 1.3, 2.5
    snapped_start, snapped_end, stype, etype = snap_clip_to_sentence_boundaries(
        start, end, words, video_duration, min_dur, max_dur, 5.0
    )

    # Check start cut not inside any word
    for w in words:
        if w["s"] < snapped_start < w["e"]:
            return False, f"Start cut {snapped_start:.3f} inside '{w['w']}' [{w['s']:.1f}, {w['e']:.1f}]"

    return True, f"Continuous speech: start cut {snapped_start:.3f} not inside word"


def test_duration_repair_max_dur_not_inside_word():
    """
    Regression test for Video 07 Clip 5 bug:
    Duration repair for max_duration must not push end cut inside next word.

    Scenario: clip after word-snap has duration > max_duration.
    Repair sets target = start + max_duration, finds previous word end,
    adds 0.2s padding. If next word starts immediately (gap=0),
    the 0.2s padding pushes cut INSIDE the next word.

    The fix: clamp to min(previous_word_end + padding, next_word_start).
    """
    # Words with continuous speech, then a sentence end, then continuous
    words = [
        _word("The", 0.0, 0.3),
        _word("quick", 0.3, 0.6),
        _word("brown", 0.6, 0.9),
        _word("fox.", 0.9, 1.2),     # sentence end, no gap after
        _word("Jumps", 1.2, 1.5),    # starts immediately at 1.2
        _word("over", 1.5, 1.8),
        _word("the", 1.8, 2.1),
        _word("lazy", 2.1, 2.4),
        _word("dog.", 2.4, 2.7),
    ]
    video_duration = 10.0
    min_dur, max_dur = 1.0, 60.0

    # To trigger the bug: need max_duration such that target falls right at "fox." end (1.2).
    # start=0.15, max_duration=1.0 -> target=1.15.
    # earlier ends <= 1.15: "brown" at 0.9 (since "fox." at 1.2 > 1.15).
    # max_earlier = 0.9.
    # new_end = 0.9 + 0.2 = 1.1. Next word "fox." starts at 0.9... wait.

    # Better: start=0.0, max_duration=1.15 -> target=1.15.
    # Earlier ends <= 1.15: "brown" at 0.9 (since "fox." at 1.2 > 1.15).
    # max_earlier = 0.9.
    # new_end = 0.9 + 0.2 = 1.1. Next word "fox." starts at 0.9? No, "fox." starts at 0.9, ends at 1.2.
    # "Jumps" starts at 1.2. 1.1 < 1.2, OK.

    # To get max_earlier = "fox." at 1.2, need target >= 1.2.
    # start=0.0, max_duration=1.25 -> target=1.25.
    # Earlier ends <= 1.25: "fox." at 1.2.
    # max_earlier = 1.2.
    # new_end = 1.2 + 0.2 = 1.4.
    # Next word "Jumps" starts at 1.2. 1.4 > 1.2 -> INSIDE "Jumps"!

    # But we want min_duration=1.0, max_duration slightly less so repair triggers.
    # Let's use start=0.1, end=1.3 (proposed). Word-snap end to 1.2 ("fox.").
    # Duration = 1.2 - 0.1 = 1.1.
    # If max_duration=1.0, repair triggers.
    # target = 0.1 + 1.0 = 1.1.
    # Earlier ends <= 1.1: "brown" at 0.9.
    # max_earlier = 0.9. new_end = 1.1. OK.

    # Need target to be >= 1.2 so "fox." is included.
    # start=0.0, max_duration=1.2 -> target=1.2.
    # Earlier ends <= 1.2: "fox." at 1.2.
    # max_earlier = 1.2. new_end = 1.4 -> INSIDE "Jumps".

    # But we also need min_duration <= duration <= max_duration after repair.
    # With start=0.0, max_duration=1.2, min_duration=1.0.
    # After repair: end=1.2 (clamped to next_word_start=1.2), duration=1.2.
    # This is within [1.0, 1.2]. OK.

    start, end = 0.0, 1.3  # proposed
    snapped_start, snapped_end = snap_clip_to_words(
        start, end, words, video_duration, min_dur, max_duration=1.2,
        search_window=1.5, max_lead=0.35, max_tail=0.45
    )

    # Check if end cut is inside a word
    for w in words:
        if w["s"] < snapped_end < w["e"]:
            return False, f"Duration repair bug: end cut {snapped_end:.3f} inside '{w['w']}' [{w['s']:.1f}, {w['e']:.1f}] (start={snapped_start:.3f})"

    # Verify duration is within bounds
    dur = snapped_end - snapped_start
    if dur + 1e-9 < min_dur or dur - 1e-9 > max_dur:
        return False, f"Duration {dur:.3f} outside [{min_dur}, {max_dur}]"

    return True, f"Duration repair: end cut {snapped_end:.3f} not inside word, duration={dur:.3f}"


def test_tiered_policy_equals_current_when_off():
    """Test (a): with BOUNDARY_POLICY off (default), tiered output equals current snap on fixture data."""
    words = make_sentence_words()
    video_duration = 10.0
    min_dur, max_dur = 1.0, 60.0

    # Test several clips
    test_clips = [
        (1.5, 4.0),
        (2.0, 4.0),
        (0.5, 3.0),
    ]

    for start, end in test_clips:
        # Get word-snapped input
        ws, we = snap_clip_to_words(start, end, words, video_duration, min_dur, max_dur)

        # Current policy (default)
        current_start, current_end, c_stype, c_etype = snap_clip_to_sentence_boundaries(
            ws, we, words, video_duration, min_dur, max_dur, 5.0
        )

        # Tiered policy with BOUNDARY_POLICY not set (should default to current)
        tiered_start, tiered_end, t_stype, t_etype = snap_clip(
            ws, we, words, video_duration, min_dur, max_dur, 5.0,
            lead_pad=0.10, tail_pad=0.25, min_gap=0.4
        )

        if abs(current_start - tiered_start) > 1e-9 or abs(current_end - tiered_end) > 1e-9:
            return False, f"Mismatch: current=({current_start:.3f}, {current_end:.3f}) tiered=({tiered_start:.3f}, {tiered_end:.3f}) for input ({ws:.3f}, {we:.3f})"

    return True, "Tiered policy (default) equals current policy on fixture data"


def test_tiered_policy_property_no_cut_inside_word():
    """Test (b): property test with tiered - no cut inside word, duration 15-60s, max shift 8s."""
    words = make_sentence_words()
    video_duration = 10.0
    min_dur, max_dur = 15.0, 60.0

    for _ in range(100):
        # Generate word-snapped clip
        start, end = word_snap_random_clip(words, video_duration, min_dur, max_dur)

        snapped_start, snapped_end, stype, etype = snap_clip_tiered(
            start, end, words, video_duration, min_dur, max_dur, 8.0,
            lead_pad=0.10, tail_pad=0.25, min_gap=0.2
        )

        # Check start cut not inside any word
        for w in words:
            if w["s"] < snapped_start < w["e"]:
                return False, f"Start cut {snapped_start:.3f} inside word '{w['w']}' [{w['s']:.1f}, {w['e']:.1f}] (type={stype})"

        # Check end cut not inside any word
        for w in words:
            if w["s"] < snapped_end < w["e"]:
                return False, f"End cut {snapped_end:.3f} inside word '{w['w']}' [{w['s']:.1f}, {w['e']:.1f}] (type={etype})"

        # Check duration bounds
        dur = snapped_end - snapped_start
        if dur + 1e-9 < min_dur or dur - 1e-9 > max_dur:
            return False, f"Duration {dur:.3f} outside [{min_dur}, {max_dur}]"

        # Check max shift from word-snapped input
        if abs(snapped_start - start) > 8.0 + 1e-9:
            return False, f"Start shift {abs(snapped_start - start):.3f} > 8s"
        if abs(snapped_end - end) > 8.0 + 1e-9:
            return False, f"End shift {abs(snapped_end - end):.3f} > 8s"

    return True, "All 100 tiered clips: no cuts inside words, duration 15-60s, max shift 8s"


def test_tiered_prefers_strong_over_closer_punct_only():
    """Test (c): tiered prefers STRONG boundary over closer PUNCT_ONLY one."""
    # Scenario:
    # Word A ends at 1.0 with punctuation (gap 0.1s) -> PUNCT_ONLY boundary
    # Word B ends at 2.0 with gap 0.3s -> STRONG boundary
    # Clip proposed start at 1.1 (near PUNCT_ONLY), should prefer STRONG at 2.0
    words = [
        _word("First", 0.0, 0.5),
        _word("sentence.", 0.5, 1.0),    # punctuation, gap 0.1s -> PUNCT_ONLY
        _word("Second", 1.1, 1.6),        # NO GAP, capitalized
        _word("sentence.", 1.6, 2.0),     # punctuation, gap 0.3s -> STRONG (gap >= 0.25)
        _word("Third", 2.3, 2.8),
        _word("sentence.", 2.8, 3.2),
    ]
    video_duration = 10.0
    min_dur, max_dur = 1.0, 60.0

    # Word-snap the proposed clip
    ws, we = snap_clip_to_words(1.1, 5.0, words, video_duration, min_dur, max_dur)

    # Apply tiered policy
    snapped_start, snapped_end, stype, etype = snap_clip_tiered(
        ws, we, words, video_duration, min_dur, max_dur, 8.0,
        lead_pad=0.10, tail_pad=0.25, min_gap=0.2
    )

    # The STRONG boundary is at gap between "Second" (ends 1.6) and "sentence." (starts 2.0? wait)
    # Actually: "Second" ends 1.6, "sentence." starts 1.6 (no gap), "sentence." ends 2.0, "Third" starts 2.3 (gap 0.3)
    # So STRONG boundary is at 2.0 (end of "sentence.") with gap 0.3s to next word
    # PUNCT_ONLY boundary is at 1.0 (end of "sentence.") with gap 0.1s

    # Start proposed at 1.1, PUNCT_ONLY at 1.0 (shift 0.1), STRONG at 2.0 (shift 0.9)
    # Tiered should prefer STRONG (shift 0.9) over PUNCT_ONLY (shift 0.1)
    # So snapped_start should be ~1.9 (2.0 - 0.1 lead_pad)

    if abs(snapped_start - 1.9) > 0.1:
        return False, f"Expected start ~1.9 (STRONG boundary), got {snapped_start:.3f} (type={stype})"

    return True, f"Tiered prefers STRONG (shift 0.9) over PUNCT_ONLY (shift 0.1): start={snapped_start:.3f}"


def run_all_tests():
    tests = [
        ("test_no_cut_inside_word_property", test_no_cut_inside_word_property),
        ("test_duration_bounds_property", test_duration_bounds_property),
        ("test_flag_off_returns_unchanged", test_flag_off_returns_unchanged),
        ("test_start_snap_to_sentence_end_not_inside_next_word", test_start_snap_to_sentence_end_not_inside_next_word),
        ("test_end_snap_to_sentence_start_not_inside_prev_word", test_end_snap_to_sentence_start_not_inside_prev_word),
        ("test_pause_boundary_not_inside_word", test_pause_boundary_not_inside_word),
        ("test_continuous_speech_no_cut_inside_word", test_continuous_speech_no_cut_inside_word),
        ("test_duration_repair_max_dur_not_inside_word", test_duration_repair_max_dur_not_inside_word),
        ("test_tiered_policy_equals_current_when_off", test_tiered_policy_equals_current_when_off),
        ("test_tiered_policy_property_no_cut_inside_word", test_tiered_policy_property_no_cut_inside_word),
        ("test_tiered_prefers_strong_over_closer_punct_only", test_tiered_prefers_strong_over_closer_punct_only),
    ]

    print("Running bug demonstration tests...")
    print("=" * 70)

    results = []
    for name, test_fn in tests:
        try:
            passed, msg = test_fn()
            status = "PASS" if passed else "FAIL"
            print(f"  {status}: {name}")
            print(f"       {msg}")
            results.append((name, passed, msg))
        except Exception as e:
            print(f"  ERROR: {name}")
            print(f"       {e}")
            results.append((name, False, str(e)))

    print("=" * 70)
    passed_count = sum(1 for _, p, _ in results if p)
    print(f"Results: {passed_count}/{len(results)} passed")

    return results


if __name__ == "__main__":
    run_all_tests()