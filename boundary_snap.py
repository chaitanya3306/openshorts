"""
Sentence-boundary snapping for clip boundaries.

Pure function module: no heavy imports, no I/O, no platform-specific code.
Can be unit-tested on any platform without main.py or fcntl.
"""
import os
from typing import List, Dict, Tuple, Optional


def _read_env_float(name: str, default: float) -> float:
    """Read a float from environment, falling back to default on parse error."""
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _is_sentence_end(word_text: str) -> bool:
    """Check if a word ends with sentence-terminating punctuation."""
    w = word_text.strip()
    return w.endswith('.') or w.endswith('?') or w.endswith('!')


def _is_sentence_start(word_text: str) -> bool:
    """Check if a word looks like a sentence start (capitalized)."""
    w = word_text.strip()
    return w != "" and w[0].isupper()


def find_sentence_boundaries(words: List[Dict], min_gap: float = 0.4) -> Tuple[List[float], List[float]]:
    """
    Find all sentence boundaries in the word list.

    Returns:
        (sentence_ends, sentence_starts) where each is a list of timestamps.
        - sentence_ends: timestamps of word END where word ends with .?!
          AND (gap to next word >= min_gap OR next word is capitalized)
        - sentence_starts: timestamps of word START where word is capitalized
          AND (gap from previous word >= min_gap OR previous word ends with .?!)
    """
    if not words:
        return [], []

    sentence_ends = []
    sentence_starts = []

    for i, w in enumerate(words):
        word_text = w.get("w", "")
        start = float(w.get("s", 0))
        end = float(w.get("e", 0))

        # Check for sentence END
        if _is_sentence_end(word_text):
            if i + 1 < len(words):
                next_word = words[i + 1]
                next_start = float(next_word.get("s", 0))
                gap = next_start - end
                next_text = next_word.get("w", "").strip()
                if gap >= min_gap or _is_sentence_start(next_text):
                    sentence_ends.append(end)
            else:
                # Last word in transcript - treat as sentence end
                sentence_ends.append(end)

        # Check for sentence START
        if _is_sentence_start(word_text):
            if i == 0:
                sentence_starts.append(start)
            else:
                prev_word = words[i - 1]
                prev_end = float(prev_word.get("e", 0))
                gap = start - prev_end
                prev_text = prev_word.get("w", "").strip()
                if gap >= min_gap or _is_sentence_end(prev_text):
                    sentence_starts.append(start)

    return sentence_ends, sentence_starts


def snap_clip_to_sentence_boundaries(
    start: float,
    end: float,
    words: List[Dict],
    video_duration: float,
    min_duration: float,
    max_duration: float,
    boundary_snap_seconds: float,
    lead_pad: float = 0.10,
    tail_pad: float = 0.25,
    min_gap: float = 0.4
) -> Tuple[float, float, str, str]:
    """
    Snap clip boundaries to the nearest sentence boundaries within a time window.

    Args:
        start: word-snapped clip start time
        end: word-snapped clip end time
        words: full word list for the video
        video_duration: total video duration
        min_duration: minimum clip duration (CLIP_MIN_SECONDS)
        max_duration: maximum clip duration (CLIP_MAX_SECONDS)
        boundary_snap_seconds: max shift allowed per side (BOUNDARY_SNAP_SECONDS)
        lead_pad: padding before first word of sentence (default 0.10s)
        tail_pad: padding after last word of sentence (default 0.25s)
        min_gap: minimum gap to consider a sentence boundary (default 0.4s)

    Returns:
        (new_start, new_end, start_boundary_type, end_boundary_type)
        where boundary_type is one of:
        - "sentence_end" / "sentence_start" / "pause" (for the start boundary)
        - "sentence_end" / "sentence_start" / "pause" (for the end boundary)
        - "no_boundary_in_range" if no valid candidate found within window
        - "constraint_violation" if candidate would violate min/max duration

    The function searches BOTH directions for each boundary:
    - For START: earlier (extend back) and later (trim forward)
    - For END: later (extend forward) and earlier (trim back)
    Picks the candidate with smallest absolute shift that satisfies duration constraints.
    """
    # Default: no boundary snapping, return original
    if boundary_snap_seconds <= 0 or not words:
        return start, end, "off", "off"

    # Find all sentence boundaries
    sentence_ends, sentence_starts = find_sentence_boundaries(words, min_gap)

    # Also find pause boundaries (gaps >= min_gap between consecutive words)
    pause_starts = []  # start of word after a pause
    pause_ends = []    # end of word before a pause
    for i in range(len(words) - 1):
        w1 = words[i]
        w2 = words[i + 1]
        gap = float(w2.get("s", 0)) - float(w1.get("e", 0))
        if gap >= min_gap:
            pause_ends.append(float(w1.get("e", 0)))
            pause_starts.append(float(w2.get("s", 0)))

    # --- START boundary candidates ---
    start_candidates = []

    # Helper: add start candidate with correct padding based on boundary type
    def add_start_candidate(t: float, btype: str, is_earlier: bool):
        """Add a start candidate. is_earlier=True means t <= start (extend back)."""
        shift = start - t if is_earlier else t - start
        if shift <= boundary_snap_seconds:
            if btype in ("sentence_start", "pause_start"):
                # Pad before the boundary
                candidate = max(0.0, t - lead_pad)
            else:  # sentence_end or pause_end
                # Pad after the boundary
                candidate = min(float(video_duration), t + tail_pad)
            start_candidates.append((candidate, shift, btype))

    # Earlier candidates (extend back): sentence_starts, pause_starts, sentence_ends, pause_ends
    for t in sentence_starts:
        if t <= start:
            add_start_candidate(t, "sentence_start", True)
    for t in pause_starts:
        if t <= start:
            add_start_candidate(t, "pause_start", True)
    for t in sentence_ends:
        if t <= start:
            add_start_candidate(t, "sentence_end", True)
    for t in pause_ends:
        if t <= start:
            add_start_candidate(t, "pause_end", True)

    # Later candidates (trim forward): sentence_starts, pause_starts, sentence_ends, pause_ends
    for t in sentence_starts:
        if t > start:
            add_start_candidate(t, "sentence_start", False)
    for t in pause_starts:
        if t > start:
            add_start_candidate(t, "pause_start", False)
    for t in sentence_ends:
        if t > start:
            add_start_candidate(t, "sentence_end", False)
    for t in pause_ends:
        if t > start:
            add_start_candidate(t, "pause_end", False)

    # --- END boundary candidates ---
    end_candidates = []

    def add_end_candidate(t: float, btype: str, is_later: bool):
        """Add an end candidate. is_later=True means t >= end (extend forward)."""
        shift = t - end if is_later else end - t
        if shift <= boundary_snap_seconds:
            if btype in ("sentence_end", "pause_end"):
                # Pad after the boundary
                candidate = min(float(video_duration), t + tail_pad)
            else:  # sentence_start or pause_start
                # Pad before the boundary
                candidate = max(0.0, t - lead_pad)
            end_candidates.append((candidate, shift, btype))

    # Later candidates (extend forward): sentence_ends, pause_ends, sentence_starts, pause_starts
    for t in sentence_ends:
        if t >= end:
            add_end_candidate(t, "sentence_end", True)
    for t in pause_ends:
        if t >= end:
            add_end_candidate(t, "pause_end", True)
    for t in sentence_starts:
        if t >= end:
            add_end_candidate(t, "sentence_start", True)
    for t in pause_starts:
        if t >= end:
            add_end_candidate(t, "pause_start", True)

    # Earlier candidates (trim back): sentence_ends, pause_ends, sentence_starts, pause_starts
    for t in sentence_ends:
        if t < end:
            add_end_candidate(t, "sentence_end", False)
    for t in pause_ends:
        if t < end:
            add_end_candidate(t, "pause_end", False)
    for t in sentence_starts:
        if t < end:
            add_end_candidate(t, "sentence_start", False)
    for t in pause_starts:
        if t < end:
            add_end_candidate(t, "pause_start", False)

    # Pick best start candidate (smallest absolute shift that satisfies constraints)
    best_start = start
    best_start_type = "no_boundary_in_range"

    for cand_start, shift, btype in sorted(start_candidates, key=lambda x: abs(x[1])):
        # Check duration constraint with current end
        # Use small epsilon for floating-point safety
        eps = 1e-9
        if cand_start < end and end - cand_start + eps >= min_duration and end - cand_start - eps <= max_duration:
            best_start = cand_start
            best_start_type = btype
            break

    # Pick best end candidate (smallest absolute shift that satisfies constraints)
    best_end = end
    best_end_type = "no_boundary_in_range"

    for cand_end, shift, btype in sorted(end_candidates, key=lambda x: abs(x[1])):
        # Check duration constraint with chosen start
        eps = 1e-9
        if cand_end > best_start and cand_end - best_start + eps >= min_duration and cand_end - best_start - eps <= max_duration:
            best_end = cand_end
            best_end_type = btype
            break

    # If no valid candidates found for either boundary, keep original
    if best_start == start:
        best_start_type = "no_boundary_in_range"
    if best_end == end:
        best_end_type = "no_boundary_in_range"

    # Final validation with epsilon for floating-point safety
    eps = 1e-9
    if best_end <= best_start or best_end - best_start + eps < min_duration or best_end - best_start - eps > max_duration:
        return start, end, "constraint_violation", "constraint_violation"

    return round(best_start, 3), round(best_end, 3), best_start_type, best_end_type


def get_boundary_params() -> dict:
    """Read boundary snap parameters from environment."""
    return {
        "boundary_snap_seconds": _read_env_float("BOUNDARY_SNAP_SECONDS", 0.0),
        "lead_pad": _read_env_float("BOUNDARY_LEAD_PAD", 0.10),
        "tail_pad": _read_env_float("BOUNDARY_TAIL_PAD", 0.25),
        "min_gap": _read_env_float("BOUNDARY_MIN_GAP", 0.4),
    }


# Re-export for convenience
__all__ = [
    "find_sentence_boundaries",
    "snap_clip_to_sentence_boundaries",
    "get_boundary_params",
]