"""
Video resolution and aspect ratio evaluation.
"""
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

TARGET_WIDTH = 1080
TARGET_HEIGHT = 1920
TARGET_ASPECT = 9 / 16
ASPECT_TOLERANCE = 0.02  # ~2% tolerance


def evaluate_resolution(video_path: str, ffprobe_info: Dict) -> Dict[str, Any]:
    """
    Evaluate video resolution and aspect ratio.

    Returns:
        Dict with: width, height, aspect_ratio, is_vertical,
                   matches_target, letterboxing, pillarboxing, warnings
    """
    result = {
        "width": None,
        "height": None,
        "aspect_ratio": None,
        "is_vertical": False,
        "matches_target": False,
        "letterboxing": False,
        "pillarboxing": False,
        "warnings": []
    }

    streams = ffprobe_info.get("streams", [])
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)

    if not video_stream:
        result["warnings"].append("No video stream found")
        return result

    width = video_stream.get("width")
    height = video_stream.get("height")

    if not width or not height:
        result["warnings"].append("Could not determine video dimensions")
        return result

    result["width"] = width
    result["height"] = height
    result["aspect_ratio"] = round(width / height, 4)
    result["is_vertical"] = height > width

    # Check for letterboxing/pillarboxing by sampling frames
    # This is a heuristic - black bars would show as low variance regions
    # For now, just check aspect ratio match
    aspect_diff = abs(result["aspect_ratio"] - TARGET_ASPECT)
    result["matches_target"] = aspect_diff <= ASPECT_TOLERANCE

    if not result["matches_target"]:
        if result["aspect_ratio"] > TARGET_ASPECT:
            result["pillarboxing"] = True
            result["warnings"].append(
                f"Aspect ratio {result['aspect_ratio']:.4f} wider than 9:16 "
                f"({TARGET_ASPECT:.4f}) - possible pillarboxing"
            )
        else:
            result["letterboxing"] = True
            result["warnings"].append(
                f"Aspect ratio {result['aspect_ratio']:.4f} taller than 9:16 "
                f"({TARGET_ASPECT:.4f}) - possible letterboxing"
            )

    # Check exact target resolution
    if width != TARGET_WIDTH or height != TARGET_HEIGHT:
        result["warnings"].append(
            f"Resolution {width}x{height} differs from target {TARGET_WIDTH}x{TARGET_HEIGHT}"
        )

    return result