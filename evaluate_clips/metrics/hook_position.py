"""
Hook overlay positioning evaluation.
"""
from typing import Dict, Any, Optional, List
import logging

logger = logging.getLogger(__name__)

# Platform safe zones (as fractions of frame dimensions)
SAFE_ZONES = {
    "top": 0.15,      # Top 15% - avoid for hooks
    "bottom": 0.20,   # Bottom 20% - captions/UI
    "left": 0.10,     # Left 10%
    "right": 0.10,    # Right 10%
}


def evaluate_hook_position(recipe: Optional[Dict], frames: List = None,
                           face_detections: List[List[Dict]] = None) -> Dict[str, Any]:
    """
    Evaluate hook overlay positioning against safe zones.

    Returns:
        Dict with: hook_present, hook_bbox, in_safe_zone,
                   overlaps_face, overlaps_caption_zone, warnings
    """
    result = {
        "hook_present": None,  # None = unavailable, True/False = evaluated
        "hook_bbox": None,
        "in_safe_zone": None,  # None = unavailable, True/False = evaluated
        "overlaps_face": None,
        "overlaps_caption_zone": None,
        "warnings": []
    }

    if not recipe or "hook" not in recipe:
        result["warnings"].append("No hook data in recipe")
        return result

    hook = recipe["hook"]
    if not hook:
        result["warnings"].append("Hook field present but empty")
        return result

    result["hook_present"] = True

    # Hook bbox from recipe (normalized 0-1 or pixel coordinates)
    # Expected format: {"x": 0.5, "y": 0.2, "width": 0.6, "height": 0.15} normalized
    # or pixel values if frame dimensions known
    hx = hook.get("x", 0.5)
    hy = hook.get("y", 0.15)
    hw = hook.get("width", 0.6)
    hh = hook.get("height", 0.15)

    # Assume normalized if values <= 1
    if hx <= 1 and hy <= 1 and hw <= 1 and hh <= 1:
        result["hook_bbox"] = {
            "x": hx, "y": hy, "width": hw, "height": hh,
            "normalized": True
        }
    else:
        result["hook_bbox"] = {
            "x": hx, "y": hy, "width": hw, "height": hh,
            "normalized": False
        }

    # Check safe zones (assuming normalized coordinates)
    hook_left = hx - hw/2
    hook_right = hx + hw/2
    hook_top = hy - hh/2
    hook_bottom = hy + hh/2

    # Default to safe, will be set to False if overlaps
    result["in_safe_zone"] = True
    result["overlaps_face"] = False
    result["overlaps_caption_zone"] = False

    # Check if hook overlaps unsafe zones
    unsafe = []
    if hook_top < SAFE_ZONES["top"]:
        unsafe.append("top")
        result["in_safe_zone"] = False
    if hook_bottom > 1 - SAFE_ZONES["bottom"]:
        unsafe.append("bottom (caption zone)")
        result["overlaps_caption_zone"] = True
        result["in_safe_zone"] = False
    if hook_left < SAFE_ZONES["left"]:
        unsafe.append("left")
        result["in_safe_zone"] = False
    if hook_right > 1 - SAFE_ZONES["right"]:
        unsafe.append("right")
        result["in_safe_zone"] = False

    if unsafe:
        result["warnings"].append(f"Hook overlaps unsafe zones: {', '.join(unsafe)}")

    # Check overlap with faces (if face detections provided)
    if face_detections and frames:
        frame_height = frames[0].shape[0] if frames[0] is not None else 1920
        frame_width = frames[0].shape[1] if frames[0] is not None else 1080

        # Convert hook to pixel coordinates
        hook_px = {
            "x1": hook_left * frame_width,
            "y1": hook_top * frame_height,
            "x2": hook_right * frame_width,
            "y2": hook_bottom * frame_height
        }

        # Check overlap with faces in sampled frames
        for frame_dets in face_detections:
            for det in frame_dets:
                bbox = det["bbox"]  # [x1, y1, x2, y2]
                # Check overlap
                if (hook_px["x1"] < bbox[2] and hook_px["x2"] > bbox[0] and
                    hook_px["y1"] < bbox[3] and hook_px["y2"] > bbox[1]):
                    result["overlaps_face"] = True
                    result["warnings"].append("Hook overlaps detected face region")
                    break
            if result["overlaps_face"]:
                break

    return result