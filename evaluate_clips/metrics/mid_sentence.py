"""
Mid-sentence cut detection.
"""
from typing import Dict, Any, Optional, List
import logging

logger = logging.getLogger(__name__)

WORD_GAP_THRESHOLD = 0.3  # seconds - gap < this = potential mid-word cut


def evaluate_mid_sentence_cuts(transcript: Optional[Dict], clip_start: float = 0,
                               clip_end: float = 60) -> Dict[str, Any]:
    """
    Evaluate potential mid-sentence/word cuts at clip boundaries.

    Compares clip boundaries against word timestamps from transcript.

    Returns:
        Dict with: start_cut_risk (None=unavailable), end_cut_risk (None=unavailable),
                   start_gap, end_gap, words_at_boundaries, warnings
    """
    result = {
        "start_cut_risk": None,  # None = unavailable, True/False = evaluated
        "end_cut_risk": None,
        "start_gap": None,
        "end_gap": None,
        "words_at_boundaries": [],
        "warnings": []
    }

    if not transcript:
        result["warnings"].append("No transcript available for mid-sentence cut detection")
        return result

    words = transcript.get("words", [])
    if not words:
        result["warnings"].append("Transcript has no word-level timestamps")
        return result

    # Check clip start boundary
    # Find word that starts closest to clip_start
    start_words = [w for w in words if w.get("start", 0) >= clip_start - 1.0 and w.get("start", 0) <= clip_start + 1.0]
    if start_words:
        closest_start = min(start_words, key=lambda w: abs(w.get("start", 0) - clip_start))
        gap = closest_start.get("start", 0) - clip_start
        result["start_gap"] = round(gap, 3)
        result["words_at_boundaries"].append({
            "boundary": "start",
            "word": closest_start.get("w", ""),
            "word_start": closest_start.get("start", 0),
            "word_end": closest_start.get("end", 0),
            "gap": result["start_gap"]
        })
        if 0 < gap < WORD_GAP_THRESHOLD:
            result["start_cut_risk"] = True
            result["warnings"].append(
                f"Potential mid-word cut at start: word '{closest_start.get('w', '')}' "
                f"starts {gap:.2f}s after clip start (threshold: {WORD_GAP_THRESHOLD}s)"
            )
        else:
            result["start_cut_risk"] = False

    # Check clip end boundary
    end_words = [w for w in words if w.get("end", 0) >= clip_end - 1.0 and w.get("end", 0) <= clip_end + 1.0]
    if end_words:
        closest_end = min(end_words, key=lambda w: abs(w.get("end", 0) - clip_end))
        gap = clip_end - closest_end.get("end", 0)
        result["end_gap"] = round(gap, 3)
        result["words_at_boundaries"].append({
            "boundary": "end",
            "word": closest_end.get("w", ""),
            "word_start": closest_end.get("start", 0),
            "word_end": closest_end.get("end", 0),
            "gap": result["end_gap"]
        })
        if 0 < gap < WORD_GAP_THRESHOLD:
            result["end_cut_risk"] = True
            result["warnings"].append(
                f"Potential mid-word cut at end: word '{closest_end.get('w', '')}' "
                f"ends {gap:.2f}s before clip end (threshold: {WORD_GAP_THRESHOLD}s)"
            )
        else:
            result["end_cut_risk"] = False

    return result