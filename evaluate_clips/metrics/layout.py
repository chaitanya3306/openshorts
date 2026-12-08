"""
Layout classification evaluation.
"""
from typing import Dict, Any, Optional, List
import logging

logger = logging.getLogger(__name__)

LAYOUT_TYPES = [
    "TRACK", "SPLIT", "PANEL", "GENERAL",
    "SCREENCAST", "INSET", "WIDE", "ALTERNATE"
]


def classify_layout_from_ranges(layout_ranges: Optional[Dict]) -> Optional[str]:
    """Classify layout from layout_ranges sidecar."""
    if not layout_ranges:
        return None

    ranges = layout_ranges.get("ranges", [])
    if not ranges:
        return None

    # Get unique layouts used
    layouts = set(r.get("layout") for r in ranges if r.get("layout"))
    if len(layouts) == 1:
        return list(layouts)[0]
    elif layouts:
        return "MIXED:" + "+".join(sorted(layouts))
    return None


def classify_layout_from_recipe(recipe: Optional[Dict]) -> Optional[str]:
    """Classify layout from recipe."""
    if not recipe:
        return None

    # Check for layout_ranges in recipe
    if "layout_ranges" in recipe:
        return classify_layout_from_ranges(recipe["layout_ranges"])

    # Check for explicit layout field
    if "layout" in recipe:
        return recipe["layout"]

    # Check for camera_path (TRACK layout indicator)
    if "camera_path" in recipe:
        return "TRACK"

    return None


def classify_layout_heuristic(face_counts: List[int]) -> str:
    """Heuristic layout classification from face counts per frame."""
    if not face_counts:
        return "GENERAL"

    avg_faces = sum(face_counts) / len(face_counts)
    max_faces = max(face_counts)

    if max_faces >= 3:
        return "PANEL"
    elif max_faces == 2:
        return "SPLIT"
    elif avg_faces >= 0.5:
        return "TRACK"
    else:
        return "GENERAL"


def evaluate_layout(video_path: str, ffprobe_info: Dict, recipe: Optional[Dict] = None,
                    layout_ranges: Optional[Dict] = None,
                    face_counts: Optional[List[int]] = None) -> Dict[str, Any]:
    """
    Evaluate layout classification.

    Returns:
        Dict with: detected_layout, source, confidence, warnings
    """
    result = {
        "detected_layout": None,
        "source": "unknown",
        "confidence": 0.0,
        "warnings": []
    }

    # Priority 1: layout_ranges sidecar (most reliable)
    layout = classify_layout_from_ranges(layout_ranges)
    if layout:
        result["detected_layout"] = layout
        result["source"] = "layout_ranges"
        result["confidence"] = 0.95
        return result

    # Priority 2: recipe
    layout = classify_layout_from_recipe(recipe)
    if layout:
        result["detected_layout"] = layout
        result["source"] = "recipe"
        result["confidence"] = 0.85
        return result

    # Priority 3: heuristic from face detection
    if face_counts is not None:
        layout = classify_layout_heuristic(face_counts)
        result["detected_layout"] = layout
        result["source"] = "heuristic"
        result["confidence"] = 0.6
        result["warnings"].append(
            f"Layout classified heuristically from face counts: {layout}. "
            "No layout_ranges or recipe available."
        )
        return result

    # No data available
    result["detected_layout"] = "UNKNOWN"
    result["source"] = "none"
    result["confidence"] = 0.0
    result["warnings"].append(
        "Could not determine layout: no layout_ranges, recipe, or face data available"
    )
    return result