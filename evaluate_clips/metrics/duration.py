"""
Clip duration evaluation.
"""
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


def evaluate_duration(video_path: str, ffprobe_info: Dict, recipe: Optional[Dict] = None,
                      transcript: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Evaluate clip duration metrics.

    Returns:
        Dict with: actual_duration, target_duration, duration_match (None if unavailable),
                   mid_sentence_risk (bool), warnings
    """
    result = {
        "actual_duration": None,
        "target_duration": None,
        "duration_match": None,  # None = unavailable, True/False = evaluated
        "mid_sentence_risk": None,  # None = unavailable, True/False = evaluated
        "warnings": []
    }

    # Get actual duration from ffprobe
    try:
        format_info = ffprobe_info.get("format", {})
        duration = float(format_info.get("duration", 0))
        result["actual_duration"] = round(duration, 3)
    except Exception as e:
        result["warnings"].append(f"Could not determine actual duration: {e}")

    # Get target duration from recipe
    if recipe:
        start = recipe.get("start", 0)
        end = recipe.get("end", 0)
        if end > start:
            result["target_duration"] = round(end - start, 3)

    # Check duration match (within 1 second tolerance) - only if target available
    if result["actual_duration"] is not None and result["target_duration"] is not None:
        diff = abs(result["actual_duration"] - result["target_duration"])
        result["duration_match"] = diff <= 1.0
        if not result["duration_match"]:
            result["warnings"].append(
                f"Duration mismatch: actual={result['actual_duration']}s, "
                f"target={result['target_duration']}s (diff={diff:.1f}s)"
            )
    elif result["target_duration"] is None:
        result["warnings"].append("No target duration available (recipe missing); duration_match not evaluated")

    # Check for mid-sentence cuts via transcript
    if transcript and result["actual_duration"]:
        words = transcript.get("words", [])
        if words:
            result["mid_sentence_risk"] = False  # Default to no risk, will be set to True if found
            # Check if clip ends near a word boundary
            clip_end = result["actual_duration"]
            # Find words near the end
            near_end = [w for w in words if abs(w.get("end", 0) - clip_end) < 0.5]
            if near_end:
                # If a word ends very close to clip end, might be mid-sentence
                last_word = max(near_end, key=lambda w: w.get("end", 0))
                if last_word.get("end", 0) > clip_end - 0.3:
                    result["mid_sentence_risk"] = True
                    result["warnings"].append(
                        f"Possible mid-sentence cut at end: last word ends at "
                        f"{last_word.get('end', 0):.2f}s, clip ends at {clip_end:.2f}s"
                    )

            # Check clip start
            clip_start = 0  # Assuming clip starts at 0 in the output file
            near_start = [w for w in words if abs(w.get("start", 0) - clip_start) < 0.5]
            if near_start:
                first_word = min(near_start, key=lambda w: w.get("start", 0))
                if first_word.get("start", 0) < clip_start + 0.3:
                    result["mid_sentence_risk"] = True
                    result["warnings"].append(
                        f"Possible mid-sentence cut at start: first word starts at "
                        f"{first_word.get('start', 0):.2f}s, clip starts at {clip_start:.2f}s"
                    )

    return result