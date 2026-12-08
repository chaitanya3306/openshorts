"""
Report generation: JSON per clip + CSV summary.
"""
import json
import csv
from pathlib import Path
from typing import Dict, List, Any
import logging

logger = logging.getLogger(__name__)


def write_json_report(clip_id: str, metrics: Dict[str, Any], output_dir: str) -> str:
    """Write per-clip JSON evaluation report."""
    output_path = Path(output_dir) / f"evaluation_{clip_id}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    report = {
        "clip_id": clip_id,
        "metrics": metrics,
        "summary": generate_clip_summary(metrics)
    }

    with open(output_path, 'w') as f:
        json.dump(report, f, indent=2)

    logger.info(f"JSON report saved: {output_path}")
    return str(output_path)


def generate_clip_summary(metrics: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a concise summary of clip quality.

    Unavailable metrics (value=None) are excluded from scoring.
    Only evaluated metrics contribute to pass/fail.
    """
    summary = {
        "overall_score": 0,
        "passed_checks": 0,
        "total_checks": 0,
        "evaluated_checks": 0,  # Checks where data was available
        "critical_issues": [],
        "warnings": []
    }

    # Collect all warnings
    all_warnings = []
    for metric_name, metric_data in metrics.items():
        if isinstance(metric_data, dict) and "warnings" in metric_data:
            all_warnings.extend([f"{metric_name}: {w}" for w in metric_data["warnings"]])

    summary["warnings"] = all_warnings

    # Define checks and scoring
    checks = [
        ("duration", "duration_match", True, "Duration matches target"),
        ("resolution", "matches_target", True, "Resolution matches 1080x1920"),
        ("loudness", "meets_target", True, "Loudness meets platform targets"),
        ("layout", "confidence", lambda v: v > 0.5, "Layout detected reliably"),
        ("face_visibility", "face_visibility_pct", lambda v: v > 50, "Faces visible in >50% frames"),
        ("subject_height", "ideal_range_ratio", lambda v: v > 0.5, "Subject height in ideal range >50%"),
        ("crop_stability", "avg_jitter_px", lambda v: v < 5, "Crop stability acceptable (<5px/frame)"),
        ("hook_position", "in_safe_zone", True, "Hook in safe zone"),
        ("caption_position", "in_safe_zone", True, "Captions in safe zone"),
        ("mid_sentence", "start_cut_risk", lambda v: not v, "No mid-sentence cut at start"),
        ("mid_sentence", "end_cut_risk", lambda v: not v, "No mid-sentence cut at end"),
    ]

    for metric_name, key, check, description in checks:
        metric_data = metrics.get(metric_name, {})
        value = metric_data.get(key)

        # Skip unavailable metrics (None = not evaluated)
        if value is None:
            summary["warnings"].append(f"SKIP: {description} (metric unavailable)")
            continue

        summary["total_checks"] += 1
        summary["evaluated_checks"] += 1

        passed = False
        if callable(check):
            passed = check(value)
        else:
            passed = bool(value) == check

        if passed:
            summary["passed_checks"] += 1
        else:
            if key in ["matches_target", "meets_target", "duration_match"]:
                summary["critical_issues"].append(f"FAIL: {description}")
            else:
                summary["warnings"].append(f"WARN: {description}")

    # Score based on evaluated checks only
    if summary["evaluated_checks"] > 0:
        summary["overall_score"] = round((summary["passed_checks"] / summary["evaluated_checks"]) * 100, 1)
    else:
        summary["overall_score"] = 0.0

    return summary


def write_csv_summary(all_results: List[Dict[str, Any]], output_dir: str) -> str:
    """Write CSV summary comparing all clips."""
    output_path = Path(output_dir) / "evaluation_summary.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if not all_results:
        logger.warning("No results to write to CSV")
        return str(output_path)

    # Flatten metrics for CSV
    rows = []
    for result in all_results:
        clip_id = result.get("clip_id", "unknown")
        metrics = result.get("metrics", {})
        summary = result.get("summary", {})

        row = {"clip_id": clip_id}

        # Add summary fields
        row["overall_score"] = summary.get("overall_score", 0)
        row["passed_checks"] = summary.get("passed_checks", 0)
        row["total_checks"] = summary.get("total_checks", 0)
        row["critical_issues"] = "; ".join(summary.get("critical_issues", []))
        row["warnings_count"] = len(summary.get("warnings", []))

        # Add key metric values
        metric_fields = {
            "duration": ["actual_duration", "target_duration", "duration_match"],
            "resolution": ["width", "height", "aspect_ratio", "matches_target"],
            "loudness": ["integrated_lufs", "true_peak_db", "lra", "meets_target"],
            "layout": ["detected_layout", "confidence"],
            "face_visibility": ["face_visibility_pct", "avg_faces_per_frame"],
            "subject_height": ["avg_subject_height_pct", "ideal_range_ratio"],
            "crop_stability": ["avg_jitter_px", "max_jitter_px", "jitter_frames_pct"],
            "hook_position": ["hook_present", "in_safe_zone", "overlaps_face"],
            "caption_position": ["captions_present", "in_safe_zone", "split_alignment_correct"],
            "mid_sentence": ["start_cut_risk", "end_cut_risk", "start_gap", "end_gap"],
        }

        for metric_name, fields in metric_fields.items():
            metric_data = metrics.get(metric_name, {})
            for field in fields:
                value = metric_data.get(field)
                if value is not None:
                    row[f"{metric_name}_{field}"] = value

        rows.append(row)

    # Write CSV
    if rows:
        fieldnames = set()
        for row in rows:
            fieldnames.update(row.keys())
        fieldnames = sorted(fieldnames)

        with open(output_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    logger.info(f"CSV summary saved: {output_path}")
    return str(output_path)


def write_warnings_log(all_results: List[Dict[str, Any]], output_dir: str) -> str:
    """Write consolidated warnings log."""
    output_path = Path(output_dir) / "evaluation_warnings.log"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        for result in all_results:
            clip_id = result.get("clip_id", "unknown")
            metrics = result.get("metrics", {})

            f.write(f"\n=== {clip_id} ===\n")
            for metric_name, metric_data in metrics.items():
                if isinstance(metric_data, dict) and "warnings" in metric_data:
                    for warning in metric_data["warnings"]:
                        f.write(f"  [{metric_name}] {warning}\n")

    logger.info(f"Warnings log saved: {output_path}")
    return str(output_path)