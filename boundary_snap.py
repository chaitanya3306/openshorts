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


def _collect_boundary_edges(words: List[Dict], min_gap: float) -> List[Tuple[float, float, str, str]]:
    """
    Collect all boundary edges as (edge_time, other_edge_time, boundary_type, edge_kind) tuples.

    A boundary exists between two consecutive words (w_prev, w_next) where either:
    - w_prev ends with . ? ! (sentence end), OR
    - gap >= min_gap (pause boundary)

    This creates TWO edges per boundary:
    - (w_prev.e, w_next.s, "sentence_end"/"pause_end", "prev_end") - the end of previous word
    - (w_next.s, w_prev.e, "sentence_start"/"pause_start", "next_start") - the start of next word

    Also handles first word (sentence start at 0) and last word (sentence end at end).
    """
    edges = []
    for i in range(len(words) - 1):
        w_prev = words[i]
        w_next = words[i + 1]
        prev_text = w_prev.get("w", "").strip()
        next_text = w_next.get("w", "").strip()
        gap = float(w_next.get("s", 0)) - float(w_prev.get("e", 0))

        is_sentence_end = prev_text.endswith('.') or prev_text.endswith('?') or prev_text.endswith('!')
        is_sentence_start = next_text and next_text[0].isupper()
        is_pause = gap >= min_gap

        # A boundary exists if there's a sentence end OR a pause
        if is_sentence_end or is_pause:
            prev_end = float(w_prev.get("e", 0))
            next_start = float(w_next.get("s", 0))

            if is_sentence_end:
                # For sentence boundaries: prev_end is "sentence_end", next_start is "sentence_start"
                edges.append((prev_end, next_start, "sentence_end", "prev_end"))
                edges.append((next_start, prev_end, "sentence_start", "next_start"))
            else:  # is_pause
                # For pause boundaries: prev_end is "pause_end", next_start is "pause_start"
                edges.append((prev_end, next_start, "pause_end", "prev_end"))
                edges.append((next_start, prev_end, "pause_start", "next_start"))

    # First word: sentence start at time 0
    if words:
        first_start = float(words[0].get("s", 0))
        if first_start == 0:
            edges.append((0.0, 0.0, "sentence_start", "next_start"))

    # Last word: sentence end at its end
    if words:
        last_word = words[-1]
        last_text = last_word.get("w", "").strip()
        last_end = float(last_word.get("e", 0))
        if last_text.endswith('.') or last_text.endswith('?') or last_text.endswith('!'):
            edges.append((last_end, last_end, "sentence_end", "prev_end"))

    return edges


def _candidate_from_edge(edge_time: float, other_edge_time: float, btype: str,
                          lead_pad: float, tail_pad: float, video_duration: float,
                          is_start_boundary: bool) -> float:
    """
    Compute candidate cut from a boundary edge.

    The formula depends on boundary TYPE (suffix _end or _start), not edge kind:
    - For _end types (sentence_end, pause_end): candidate = edge_time + tail_pad, clamped to other_edge_time
    - For _start types (sentence_start, pause_start): candidate = edge_time - lead_pad, clamped to other_edge_time

    For START boundary, we also clamp to video_duration.
    For END boundary, we also clamp to 0.0.
    """
    if btype.endswith("_end"):
        # sentence_end or pause_end: cut after the boundary (gap_start + tail_pad)
        candidate = edge_time + tail_pad
        candidate = min(candidate, other_edge_time)  # don't go into next word
    else:  # _start types: sentence_start, pause_start
        # cut before the boundary (gap_end - lead_pad)
        candidate = edge_time - lead_pad
        candidate = max(candidate, other_edge_time)  # don't go before prev word

    if is_start_boundary:
        candidate = min(candidate, video_duration)
    else:
        candidate = max(candidate, 0.0)

    return candidate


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
    Snap clip boundaries to the nearest sentence/pause boundaries within a time window.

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
        min_gap: minimum gap to consider a pause boundary (default 0.4s)

    Returns:
        (new_start, new_end, start_boundary_type, end_boundary_type)
        where boundary_type is one of:
        - "sentence_end" / "pause" (for the start boundary)
        - "sentence_end" / "pause" (for the end boundary)
        - "no_boundary_in_range" if no valid candidate found within window
        - "constraint_violation" if candidate would violate min/max duration

    The function searches BOTH directions for each boundary:
    - For START: earlier (extend back) and later (trim forward)
    - For END: later (extend forward) and earlier (trim back)
    Picks the candidate with smallest absolute shift that satisfies duration constraints.

    Boundaries are treated as gaps between consecutive words. A cut in a gap is:
    - START: max(gap_start, gap_end - lead_pad)  -- never after gap_end (next word start)
    - END:   min(gap_end, gap_start + tail_pad) -- never inside next word
    """
    # Default: no boundary snapping, return original
    if boundary_snap_seconds <= 0 or not words:
        return start, end, "off", "off"

    # Collect all boundary edges (two per gap: prev_end and next_start)
    edges = _collect_boundary_edges(words, min_gap)

    # --- START boundary candidates ---
    start_candidates = []

    for edge_time, other_edge_time, btype, edge_kind in edges:
        # Candidate cut in this gap for START boundary
        candidate = _candidate_from_edge(edge_time, other_edge_time, btype,
                                          lead_pad, tail_pad, video_duration,
                                          is_start_boundary=True)

        # Check if this candidate is within the snap window
        # Shift is computed from the BOUNDARY TIMESTAMP (edge_time), not the candidate
        # This matches the original behavior where BOUNDARY_SNAP_SECONDS limits
        # how far the boundary timestamp can be from the clip boundary
        if edge_time <= start:
            shift = start - edge_time
        else:
            shift = edge_time - start
        if abs(shift) <= boundary_snap_seconds:
            start_candidates.append((candidate, shift, btype))

    # --- END boundary candidates ---
    end_candidates = []

    for edge_time, other_edge_time, btype, edge_kind in edges:
        # Candidate cut in this gap for END boundary
        candidate = _candidate_from_edge(edge_time, other_edge_time, btype,
                                          lead_pad, tail_pad, video_duration,
                                          is_start_boundary=False)

        # Shift computed from boundary timestamp (edge_time)
        if edge_time >= end:
            shift = edge_time - end
        else:
            shift = end - edge_time
        if abs(shift) <= boundary_snap_seconds:
            end_candidates.append((candidate, shift, btype))

    # Pick best start candidate (smallest absolute shift that satisfies constraints)
    best_start = start
    best_start_type = "no_boundary_in_range"

    for cand_start, shift, btype in sorted(start_candidates, key=lambda x: abs(x[1])):
        # Check duration constraint with current end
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