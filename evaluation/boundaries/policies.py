"""
Policy prototypes for boundary snapping — offline evaluation only.
Not for production use.
"""
import os
import sys
import json
import subprocess
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from boundary_snap import (
    _collect_boundary_edges,
    _candidate_from_edge,
    _is_sentence_end,
    _is_sentence_start,
)


@dataclass
class CutStrength:
    """Classification of a cut's boundary strength."""
    classification: str  # "STRONG", "PUNCT_ONLY", "WEAK"
    gap: float
    has_sentence_punct: bool
    audio_silence_35: bool
    audio_silence_30: bool
    details: str


@dataclass
class PolicyResult:
    """Result of applying a policy to a clip."""
    start: float
    end: float
    start_type: str
    end_type: str
    start_strength: CutStrength
    end_strength: CutStrength
    shift_start: float
    shift_end: float


def _read_env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def get_audio_silence(video_path: str, cut_time: float, noise_db: float, min_silence: float, window: float = 0.3) -> bool:
    """Check if there's audio silence within window of cut_time."""
    search_start = max(0, cut_time - window)
    search_end = cut_time + window
    duration = search_end - search_start
    if duration <= 0:
        return False

    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "info",
        "-ss", str(search_start), "-t", str(duration),
        "-i", video_path,
        "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}",
        "-f", "null", "-"
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        output = result.stderr
    except Exception:
        return False

    for line in output.split('\n'):
        if 'silence_start:' in line:
            parts = line.split()
            try:
                silence_start = float(parts[parts.index('silence_start:') + 1])
                silence_end = float(parts[parts.index('silence_end:') + 1])
                silence_start += search_start
                silence_end += search_start
                if silence_start <= cut_time <= silence_end:
                    return True
                if abs(cut_time - silence_start) <= 0.3 or abs(cut_time - silence_end) <= 0.3:
                    return True
            except (ValueError, IndexError):
                continue
    return False


def classify_cut_strength(
    video_path: str,
    words: List[Dict],
    cut_time: float,
    is_start_boundary: bool,
    other_edge_time: float,
    lead_pad: float = 0.10,
    tail_pad: float = 0.25
) -> CutStrength:
    """
    Classify a cut's strength based on transcript gap, punctuation, and audio silence.

    For START boundary: cut is at or near a word START (next_word.s)
    For END boundary: cut is at or near a word END (prev_word.e)
    """
    # Find the gap this cut falls in
    gap = 0.0
    has_punct = False
    gap_prev_word = None
    gap_next_word = None

    for i in range(len(words) - 1):
        w_prev = words[i]
        w_next = words[i + 1]
        gap_start = float(w_prev.get("e", 0))
        gap_end = float(w_next.get("s", 0))

        # Check if cut_time is in or near this gap
        if is_start_boundary:
            # START cuts are near next_word.s
            if gap_end - 0.5 <= cut_time <= gap_end + 0.5:
                gap = gap_end - gap_start
                has_punct = _is_sentence_end(w_prev.get("w", ""))
                gap_prev_word = w_prev
                gap_next_word = w_next
                break
        else:
            # END cuts are near prev_word.e
            if gap_start - 0.5 <= cut_time <= gap_start + 0.5:
                gap = gap_end - gap_start
                has_punct = _is_sentence_end(w_prev.get("w", ""))
                gap_prev_word = w_prev
                gap_next_word = w_next
                break

    # Audio silence checks
    audio_35 = get_audio_silence(video_path, cut_time, -35, 0.15, 0.3)
    audio_30 = get_audio_silence(video_path, cut_time, -30, 0.1, 0.3)

    # Classification
    if gap >= 0.25 or audio_35 or audio_30:
        classification = "STRONG"
    elif has_punct and gap < 0.15 and not audio_35 and not audio_30:
        classification = "PUNCT_ONLY"
    else:
        classification = "WEAK"

    details = f"gap={gap:.3f}s, punct={has_punct}, audio35={audio_35}, audio30={audio_30}"

    return CutStrength(
        classification=classification,
        gap=gap,
        has_sentence_punct=has_punct,
        audio_silence_35=audio_35,
        audio_silence_30=audio_30,
        details=details
    )


def policy_A_current(
    proposed_start: float,
    proposed_end: float,
    words: List[Dict],
    video_duration: float,
    min_duration: float = 15.0,
    max_duration: float = 60.0,
    boundary_snap_seconds: float = 8.0,
    lead_pad: float = 0.10,
    tail_pad: float = 0.25,
    min_gap: float = 0.4
) -> Tuple[float, float, str, str]:
    """Current policy: boundary snap with min_gap=0.4"""
    from boundary_snap import snap_clip_to_sentence_boundaries
    return snap_clip_to_sentence_boundaries(
        proposed_start, proposed_end, words, video_duration,
        min_duration, max_duration, boundary_snap_seconds,
        lead_pad, tail_pad, min_gap
    )


def policy_B_min_gap_02(
    proposed_start: float,
    proposed_end: float,
    words: List[Dict],
    video_duration: float,
    min_duration: float = 15.0,
    max_duration: float = 60.0,
    boundary_snap_seconds: float = 8.0,
    lead_pad: float = 0.10,
    tail_pad: float = 0.25,
    min_gap: float = 0.2
) -> Tuple[float, float, str, str]:
    """Policy B: current policy with min_gap=0.2"""
    from boundary_snap import snap_clip_to_sentence_boundaries
    return snap_clip_to_sentence_boundaries(
        proposed_start, proposed_end, words, video_duration,
        min_duration, max_duration, boundary_snap_seconds,
        lead_pad, tail_pad, min_gap
    )


def policy_C_tiered(
    proposed_start: float,
    proposed_end: float,
    words: List[Dict],
    video_duration: float,
    video_path: str,
    min_duration: float = 15.0,
    max_duration: float = 60.0,
    boundary_snap_seconds: float = 8.0,
    lead_pad: float = 0.10,
    tail_pad: float = 0.25,
    min_gap: float = 0.2
) -> Tuple[float, float, str, str]:
    """
    Policy C: Tiered selection
    1. Find all candidate boundaries within snap window
    2. Classify each as STRONG/PUNCT_ONLY/WEAK
    3. Pick smallest-shift STRONG; else smallest-shift PUNCT_ONLY; else keep word-snapped (mark weak)
    """
    if boundary_snap_seconds <= 0 or not words:
        return proposed_start, proposed_end, "off", "off"

    # Collect all boundary edges with their types
    edges = _collect_boundary_edges(words, min_gap)

    # For each edge, compute candidate and classify strength
    def evaluate_boundary(edge_time: float, other_edge_time: float, btype: str,
                          is_start: bool, proposed: float) -> List[Dict]:
        candidate = _candidate_from_edge(edge_time, other_edge_time, btype,
                                          lead_pad, tail_pad, video_duration, is_start)

        # Check shift from proposed
        shift = abs(candidate - proposed)
        if shift > boundary_snap_seconds:
            return []

        # Check duration constraint (need both boundaries, but we'll check later)
        # For now just check candidate is valid
        if is_start:
            if candidate >= proposed_end or candidate < 0:
                return []
        else:
            if candidate <= proposed_start or candidate > video_duration:
                return []

        # Classify strength
        strength = classify_cut_strength(video_path, words, candidate, is_start, other_edge_time, lead_pad, tail_pad)

        return [{
            "candidate": candidate,
            "shift": shift,
            "btype": btype,
            "strength": strength,
            "edge_time": edge_time
        }]

    # START boundary candidates
    start_candidates = []
    for edge_time, other_edge_time, btype, edge_kind in edges:
        start_candidates.extend(evaluate_boundary(edge_time, other_edge_time, btype, True, proposed_start))

    # END boundary candidates
    end_candidates = []
    for edge_time, other_edge_time, btype, edge_kind in edges:
        end_candidates.extend(evaluate_boundary(edge_time, other_edge_time, btype, False, proposed_end))

    # Pick best start: STRONG with smallest shift, else PUNCT_ONLY, else keep proposed
    best_start = proposed_start
    best_start_type = "weak_kept"
    best_start_strength = CutStrength("WEAK", 0, False, False, False, "kept proposed")

    for tier in ["STRONG", "PUNCT_ONLY"]:
        tier_candidates = [c for c in start_candidates if c["strength"].classification == tier]
        if tier_candidates:
            best = min(tier_candidates, key=lambda x: x["shift"])
            best_start = best["candidate"]
            best_start_type = best["btype"]
            best_start_strength = best["strength"]
            break

    # Pick best end: STRONG with smallest shift, else PUNCT_ONLY, else keep proposed
    best_end = proposed_end
    best_end_type = "weak_kept"
    best_end_strength = CutStrength("WEAK", 0, False, False, False, "kept proposed")

    for tier in ["STRONG", "PUNCT_ONLY"]:
        tier_candidates = [c for c in end_candidates if c["strength"].classification == tier]
        if tier_candidates:
            best = min(tier_candidates, key=lambda x: x["shift"])
            best_end = best["candidate"]
            best_end_type = best["btype"]
            best_end_strength = best["strength"]
            break

    # Final validation with clamping to satisfy constraints
    eps = 1e-9
    if best_end <= best_start or best_end - best_start + eps < min_duration or best_end - best_start - eps > max_duration:
        # Try to clamp proposed times to satisfy constraints
        clamped_start = proposed_start
        clamped_end = proposed_end
        dur = clamped_end - clamped_start

        if dur > max_duration:
            # Trim from end first, then from start
            excess = dur - max_duration
            clamped_end = max(clamped_start + max_duration, clamped_end - excess)
            if clamped_end - clamped_start > max_duration:
                clamped_start = clamped_end - max_duration
        elif dur < min_duration:
            # Extend end first, then start
            needed = min_duration - dur
            if clamped_end + needed <= video_duration:
                clamped_end += needed
            else:
                clamped_start = max(0, clamped_start - needed)
                clamped_end = min(video_duration, clamped_end + (needed - (clamped_start - proposed_start)))

        # Final check
        if clamped_end - clamped_start >= min_duration - eps and clamped_end - clamped_start <= max_duration + eps:
            return round(clamped_start, 3), round(clamped_end, 3), "clamped", "clamped"

        return round(proposed_start, 3), round(proposed_end, 3), "constraint_violation", "constraint_violation"

    return round(best_start, 3), round(best_end, 3), best_start_type, best_end_type


def load_words(metadata_path: str) -> List[Dict]:
    with open(metadata_path) as f:
        data = json.load(f)
    words = []
    for seg in data["transcript"]["segments"]:
        for w in seg.get("words", []):
            words.append({"w": w["word"], "s": w["start"], "e": w["end"]})
    return words


def load_proposed_clips(metadata_path: str) -> List[Dict]:
    with open(metadata_path) as f:
        data = json.load(f)
    clips = []
    for clip_data in data["shorts"]:
        clips.append({
            "index": clip_data.get("index", len(clips) + 1),
            "title": clip_data["video_title_for_youtube_short"],
            "start": clip_data["proposed"][0],
            "end": clip_data["proposed"][1],
        })
    clips.sort(key=lambda c: c["start"])
    for i, c in enumerate(clips):
        c["index"] = i + 1
    return clips


def load_final_clips(metadata_path: str) -> List[Dict]:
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


def get_video_duration(metadata_path: str) -> float:
    with open(metadata_path) as f:
        data = json.load(f)
    dur = data.get("duration")
    if dur is not None:
        return float(dur)
    # Fallback: last word end time
    last_end = 0.0
    for seg in data["transcript"]["segments"]:
        for w in seg.get("words", []):
            if w["end"] > last_end:
                last_end = w["end"]
    return last_end


if __name__ == "__main__":
    import sys
    video_id = sys.argv[1] if len(sys.argv) > 1 else "01"
    metadata_dir = sys.argv[2] if len(sys.argv) > 2 else "E:/openshorts_benchmark/runs/snap8"
    video_dir = sys.argv[3] if len(sys.argv) > 3 else "E:/openshorts_benchmark/videos_h264"

    metadata_path = f"{metadata_dir}/{video_id}/{video_id}_metadata.json"
    video_path = f"{video_dir}/{video_id}.mp4"

    words = load_words(metadata_path)
    proposed_clips = load_proposed_clips(metadata_path)
    video_duration = get_video_duration(metadata_path)

    print(f"Video {video_id}: {len(proposed_clips)} proposed clips, {len(words)} words, duration={video_duration:.1f}s")

    for clip in proposed_clips:
        # Policy A
        a_start, a_end, a_stype, a_etype = policy_A_current(
            clip["start"], clip["end"], words, video_duration
        )
        a_start_str = classify_cut_strength(video_path, words, a_start, True, a_end)
        a_end_str = classify_cut_strength(video_path, words, a_end, False, a_start)

        # Policy B
        b_start, b_end, b_stype, b_etype = policy_B_min_gap_02(
            clip["start"], clip["end"], words, video_duration
        )
        b_start_str = classify_cut_strength(video_path, words, b_start, True, b_end)
        b_end_str = classify_cut_strength(video_path, words, b_end, False, b_start)

        # Policy C
        c_start, c_end, c_stype, c_etype = policy_C_tiered(
            clip["start"], clip["end"], words, video_duration, video_path
        )
        c_start_str = classify_cut_strength(video_path, words, c_start, True, c_end)
        c_end_str = classify_cut_strength(video_path, words, c_end, False, c_start)

        print(f"\nClip {clip['index']}: {clip['title'][:40]}")
        print(f"  Proposed: {clip['start']:.3f}-{clip['end']:.3f}")
        print(f"  A: {a_start:.3f}-{a_end:.3f} [{a_stype}/{a_etype}] S={a_start_str.classification} E={a_end_str.classification}")
        print(f"  B: {b_start:.3f}-{b_end:.3f} [{b_stype}/{b_etype}] S={b_start_str.classification} E={b_end_str.classification}")
        print(f"  C: {c_start:.3f}-{c_end:.3f} [{c_stype}/{c_etype}] S={c_start_str.classification} E={c_end_str.classification}")