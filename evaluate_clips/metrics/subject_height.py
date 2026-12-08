"""
Subject height as percentage of frame evaluation.
"""
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)

IDEAL_HEIGHT_MIN = 0.60  # 60% of frame height
IDEAL_HEIGHT_MAX = 0.80  # 80% of frame height


def evaluate_subject_height(frames: List, detections: List[List[Dict]]) -> Dict[str, Any]:
    """
    Evaluate subject height as percentage of frame height.

    For solo speakers: ideal 60-80% of frame height.
    For multi-person: reports each person's height.

    Returns:
        Dict with: avg_subject_height_pct, min_subject_height_pct, max_subject_height_pct,
                   ideal_range_ratio (fraction in ideal range), warnings
    """
    result = {
        "avg_subject_height_pct": 0.0,
        "min_subject_height_pct": 0.0,
        "max_subject_height_pct": 0.0,
        "ideal_range_ratio": 0.0,
        "per_frame_heights": [],
        "warnings": []
    }

    if not frames or not detections:
        result["warnings"].append("No frames or detections provided")
        return result

    if not frames:
        result["warnings"].append("No frames to measure height")
        return result

    frame_height = frames[0].shape[0] if frames[0] is not None else 1920
    all_heights = []

    for frame, frame_dets in zip(frames, detections):
        if not frame_dets:
            continue
        # For each frame, take the largest person (main subject)
        largest = max(frame_dets, key=lambda d: (d["bbox"][3] - d["bbox"][1]) * (d["bbox"][2] - d["bbox"][0]))
        bbox = largest["bbox"]
        height_px = bbox[3] - bbox[1]
        height_pct = (height_px / frame_height) * 100
        all_heights.append(height_pct)
        result["per_frame_heights"].append(round(height_pct, 1))

    if not all_heights:
        result["warnings"].append("No subjects detected in any frame")
        return result

    result["avg_subject_height_pct"] = round(sum(all_heights) / len(all_heights), 1)
    result["min_subject_height_pct"] = round(min(all_heights), 1)
    result["max_subject_height_pct"] = round(max(all_heights), 1)

    # Fraction of frames where subject height is in ideal range
    in_ideal = sum(1 for h in all_heights if IDEAL_HEIGHT_MIN * 100 <= h <= IDEAL_HEIGHT_MAX * 100)
    result["ideal_range_ratio"] = round(in_ideal / len(all_heights), 3)

    if result["avg_subject_height_pct"] < IDEAL_HEIGHT_MIN * 100:
        result["warnings"].append(
            f"Average subject height {result['avg_subject_height_pct']:.1f}% "
            f"below ideal minimum {IDEAL_HEIGHT_MIN*100:.0f}% (too zoomed out)"
        )
    elif result["avg_subject_height_pct"] > IDEAL_HEIGHT_MAX * 100:
        result["warnings"].append(
            f"Average subject height {result['avg_subject_height_pct']:.1f}% "
            f"above ideal maximum {IDEAL_HEIGHT_MAX*100:.0f}% (too zoomed in)"
        )

    if result["ideal_range_ratio"] < 0.5:
        result["warnings"].append(
            f"Only {result['ideal_range_ratio']*100:.0f}% of frames have subject in ideal height range "
            f"({IDEAL_HEIGHT_MIN*100:.0f}-{IDEAL_HEIGHT_MAX*100:.0f}%)"
        )

    return result