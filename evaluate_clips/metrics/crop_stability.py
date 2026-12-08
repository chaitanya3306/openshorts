"""
Crop stability and jitter evaluation.

IMPORTANT: This metric measures CROP WINDOW JITTER (camera_path movement),
NOT subject/face movement. The fallback using face detections measures
subject movement which is NOT the same as crop stability.
"""
from typing import Dict, Any, List, Optional
import logging
import math

logger = logging.getLogger(__name__)

JITTER_THRESHOLD_PX = 5.0  # pixels per frame considered jitter


def evaluate_crop_stability(recipe: Optional[Dict], frames: List = None,
                            detections: List[List[Dict]] = None) -> Dict[str, Any]:
    """
    Evaluate crop stability/jitter (camera window movement).

    Best source: recipe.camera_path (smoothed camera positions) - measures ACTUAL crop jitter
    Fallback: frame-to-frame face positions - measures SUBJECT movement, NOT crop jitter

    Returns:
        Dict with: avg_jitter_px, max_jitter_px, jitter_frames_pct,
                   camera_path_available, measurement_type, warnings
    """
    result = {
        "avg_jitter_px": 0.0,
        "max_jitter_px": 0.0,
        "jitter_frames_pct": 0.0,
        "camera_path_available": False,
        "measurement_type": "unavailable",  # "camera_path" | "face_fallback" | "unavailable"
        "warnings": []
    }

    # Priority 1: Use recipe camera_path (most accurate - measures ACTUAL crop window jitter)
    if recipe and "camera_path" in recipe:
        path = recipe["camera_path"]
        if path and len(path) > 1:
            result["camera_path_available"] = True
            result["measurement_type"] = "camera_path"
            jitters = []
            for i in range(1, len(path)):
                dx = path[i][0] - path[i-1][0]
                dy = path[i][1] - path[i-1][1]
                jitter = math.hypot(dx, dy)
                jitters.append(jitter)

            if jitters:
                result["avg_jitter_px"] = round(sum(jitters) / len(jitters), 2)
                result["max_jitter_px"] = round(max(jitters), 2)
                jitter_count = sum(1 for j in jitters if j > JITTER_THRESHOLD_PX)
                result["jitter_frames_pct"] = round((jitter_count / len(jitters)) * 100, 1)

            if result["avg_jitter_px"] > JITTER_THRESHOLD_PX:
                result["warnings"].append(
                    f"High average crop jitter: {result['avg_jitter_px']:.1f}px/frame "
                    f"(threshold: {JITTER_THRESHOLD_PX}px)"
                )
            return result

    # Priority 2: Fallback - estimate from face detections
    # WARNING: This measures SUBJECT movement, NOT crop window jitter!
    if frames and detections and len(frames) == len(detections):
        centers = []
        for frame, frame_dets in zip(frames, detections):
            if frame_dets:
                # Use largest face center
                largest = max(frame_dets, key=lambda d:
                    (d["bbox"][3] - d["bbox"][1]) * (d["bbox"][2] - d["bbox"][0]))
                bbox = largest["bbox"]
                cx = (bbox[0] + bbox[2]) / 2
                cy = (bbox[1] + bbox[3]) / 2
                centers.append((cx, cy))
            else:
                centers.append(None)

        # Calculate jitter between consecutive frames with detections
        jitters = []
        prev_center = None
        for center in centers:
            if center and prev_center:
                dx = center[0] - prev_center[0]
                dy = center[1] - prev_center[1]
                jitters.append(math.hypot(dx, dy))
            prev_center = center

        if jitters:
            # Note: This measures SUBJECT movement, not crop window jitter
            # Set to None so scoring skips it (not a valid crop stability measurement)
            result["avg_jitter_px"] = None
            result["max_jitter_px"] = None
            result["jitter_frames_pct"] = None
            result["measurement_type"] = "face_fallback"
            # Store the subject movement values separately for reference
            jitter_count = sum(1 for j in jitters if j > JITTER_THRESHOLD_PX)
            result["subject_movement_avg_px"] = round(sum(jitters) / len(jitters), 2)
            result["subject_movement_max_px"] = round(max(jitters), 2)
            result["subject_movement_jitter_pct"] = round((jitter_count / len(jitters)) * 100, 1)
            result["warnings"].append(
                "MEASURES SUBJECT MOVEMENT, NOT CROP JITTER. "
                "Recipe camera_path required for actual crop stability measurement. "
                "Subject movement excluded from scoring."
            )
        else:
            result["warnings"].append("Insufficient face detections for movement estimation")
        return result

    result["warnings"].append(
        "Could not evaluate crop stability: no camera_path in recipe "
        "and insufficient face detection data"
    )
    return result