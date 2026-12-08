"""
Audio loudness evaluation (EBU R128).
"""
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

TARGET_LUFS = -14.0
TARGET_TP = -1.0  # True peak in dBTP
TARGET_LRA = 11.0  # Loudness range
LUFS_TOLERANCE = 1.0  # ±1 LUFS acceptable


def evaluate_loudness(video_path: str, loudness_data: Dict) -> Dict[str, Any]:
    """
    Evaluate audio loudness per EBU R128.

    Returns:
        Dict with: integrated_lufs, true_peak_db, lra,
                   meets_target (None=unavailable), warnings
    """
    result = {
        "integrated_lufs": None,
        "true_peak_db": None,
        "lra": None,
        "meets_target": None,  # None = unavailable, True/False = evaluated
        "warnings": []
    }

    if not loudness_data:
        result["warnings"].append("No loudness data available (ffmpeg loudnorm failed)")
        return result

    # Parse loudnorm JSON output
    try:
        result["integrated_lufs"] = float(loudness_data.get("input_i", 0))
        result["true_peak_db"] = float(loudness_data.get("input_tp", 0))
        result["lra"] = float(loudness_data.get("input_lra", 0))
    except Exception as e:
        result["warnings"].append(f"Failed to parse loudness data: {e}")
        return result

    # Check if meets platform targets
    lufs_ok = abs(result["integrated_lufs"] - TARGET_LUFS) <= LUFS_TOLERANCE
    tp_ok = result["true_peak_db"] <= TARGET_TP
    lra_ok = result["lra"] <= TARGET_LRA + 2  # Allow some flexibility

    result["meets_target"] = lufs_ok and tp_ok and lra_ok

    if not lufs_ok:
        result["warnings"].append(
            f"Integrated loudness {result['integrated_lufs']:.1f} LUFS "
            f"outside target {TARGET_LUFS}±{LUFS_TOLERANCE} LUFS"
        )
    if not tp_ok:
        result["warnings"].append(
            f"True peak {result['true_peak_db']:.1f} dBTP exceeds target {TARGET_TP} dBTP"
        )
    if not lra_ok:
        result["warnings"].append(
            f"Loudness range {result['lra']:.1f} LU exceeds recommended {TARGET_LRA} LU"
        )

    return result