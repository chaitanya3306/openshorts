"""
Face visibility percentage evaluation.
"""
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)


def evaluate_face_visibility(frames: List, detections: List[List[Dict]],
                             sample_rate: int = 5) -> Dict[str, Any]:
    """
    Evaluate percentage of frames with visible faces.

    Args:
        frames: List of sampled frames
        detections: List of detection results per frame (from YOLO)
        sample_rate: Frames per second sampled

    Returns:
        Dict with: face_visibility_pct, frames_with_faces, total_frames_sampled,
                   avg_faces_per_frame, max_faces_per_frame, warnings
    """
    result = {
        "face_visibility_pct": 0.0,
        "frames_with_faces": 0,
        "total_frames_sampled": len(frames),
        "avg_faces_per_frame": 0.0,
        "max_faces_per_frame": 0,
        "warnings": []
    }

    if not frames:
        result["warnings"].append("No frames provided for face detection")
        return result

    if not detections:
        result["warnings"].append("No detection results provided")
        return result

    frames_with_faces = sum(1 for d in detections if d)
    total_faces = sum(len(d) for d in detections)

    result["frames_with_faces"] = frames_with_faces
    result["face_visibility_pct"] = round((frames_with_faces / len(detections)) * 100, 1)
    result["avg_faces_per_frame"] = round(total_faces / len(detections), 2)
    result["max_faces_per_frame"] = max((len(d) for d in detections), default=0)

    # Per-person tracking (simple: count unique tracks not available, use max)
    if result["max_faces_per_frame"] > 1:
        result["warnings"].append(
            f"Multi-person detected (max {result['max_faces_per_frame']} faces). "
            "Per-person visibility not tracked without track IDs."
        )

    return result