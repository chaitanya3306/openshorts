#!/usr/bin/env python3
"""
OpenShorts Clip Evaluation Framework

Evaluates generated clips across 10 quality metrics:
1. Clip Duration
2. Resolution & Aspect Ratio
3. Audio Loudness (EBU R128)
4. Layout Classification
5. Face Visibility %
6. Subject Height %
7. Crop Stability (Jitter)
8. Hook Positioning
9. Caption Safe Zones
10. Mid-Sentence Cuts

Also generates contact sheets (6 frames) and JSON/CSV reports.
"""
import argparse
import sys
import os
import glob
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from evaluate_clips import utils
from evaluate_clips.metrics import (
    evaluate_duration,
    evaluate_resolution,
    evaluate_loudness,
    evaluate_layout,
    evaluate_face_visibility,
    evaluate_subject_height,
    evaluate_crop_stability,
    evaluate_hook_position,
    evaluate_caption_position,
    evaluate_mid_sentence_cuts,
)
from evaluate_clips.contact_sheet import generate_contact_sheet
from evaluate_clips.report import (
    write_json_report,
    write_csv_summary,
    write_warnings_log,
)

# Try to import YOLO model (from main.py)
try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger(__name__)


def load_yolo_model():
    """Load YOLO model for face/person detection."""
    if not YOLO_AVAILABLE:
        logger.warning("ultralytics not available, face detection disabled")
        return None

    model_path = os.environ.get("YOLO_MODEL_PATH", "yolov8n.pt")
    try:
        model = YOLO(model_path)
        logger.info(f"Loaded YOLO model: {model_path}")
        return model
    except Exception as e:
        logger.warning(f"Failed to load YOLO model: {e}")
        return None


def evaluate_single_clip(clip_path: str, model, args) -> Dict[str, Any]:
    """Evaluate a single clip and return all metrics."""
    clip_id = Path(clip_path).stem
    logger.info(f"Evaluating: {clip_id}")

    result = {"clip_id": clip_id, "clip_path": clip_path, "metrics": {}}

    # Get video info via ffprobe
    ffprobe_info = utils.get_video_info(clip_path)
    if not ffprobe_info:
        logger.warning(f"Could not get video info for {clip_path}")
        return result

    # Get loudness data
    loudness_data = utils.run_ffmpeg_loudness(clip_path)

    # Find job directory for metadata
    job_dir = utils.find_job_dir_for_clip(clip_path)
    metadata = {}
    if job_dir and not args.no_metadata:
        metadata = utils.get_clip_metadata(job_dir, Path(clip_path).name)
        logger.debug(f"Loaded metadata from {job_dir}")

    recipe = metadata.get("recipe")
    layout_ranges = metadata.get("layout_ranges")
    transcript = metadata.get("transcript")
    subtitles_path = metadata.get("subtitles_path")

    # Sample frames for visual metrics
    frames = []
    detections = []
    face_counts = []

    if not args.no_faces and model:
        frames = utils.sample_frames(clip_path, num_frames=args.sample_frames)
        if frames:
            detections = utils.detect_faces_yolo(frames, model, conf=args.face_conf)
            face_counts = [len(d) for d in detections]
            logger.debug(f"Sampled {len(frames)} frames, detected faces in {sum(1 for c in face_counts if c > 0)} frames")
        else:
            logger.warning(f"No frames sampled from {clip_path}")
    elif args.no_faces:
        logger.info("Skipping face detection (--no-faces)")

    # --- Run all metrics ---

    # 1. Duration
    result["metrics"]["duration"] = evaluate_duration(
        clip_path, ffprobe_info, recipe, transcript
    )

    # 2. Resolution
    result["metrics"]["resolution"] = evaluate_resolution(clip_path, ffprobe_info)

    # 3. Loudness
    result["metrics"]["loudness"] = evaluate_loudness(clip_path, loudness_data)

    # 4. Layout
    result["metrics"]["layout"] = evaluate_layout(
        clip_path, ffprobe_info, recipe, layout_ranges, face_counts
    )

    # 5. Face Visibility
    result["metrics"]["face_visibility"] = evaluate_face_visibility(
        frames, detections, sample_rate=args.sample_rate
    )

    # 6. Subject Height
    result["metrics"]["subject_height"] = evaluate_subject_height(frames, detections)

    # 7. Crop Stability
    result["metrics"]["crop_stability"] = evaluate_crop_stability(recipe, frames, detections)

    # 8. Hook Position
    result["metrics"]["hook_position"] = evaluate_hook_position(recipe, frames, detections)

    # 9. Caption Position
    video_stream = next((s for s in ffprobe_info.get("streams", []) if s.get("codec_type") == "video"), {})
    vw = video_stream.get("width", 1080)
    vh = video_stream.get("height", 1920)
    result["metrics"]["caption_position"] = evaluate_caption_position(
        subtitles_path, layout_ranges, vw, vh
    )

    # 10. Mid-Sentence Cuts
    clip_start = recipe.get("start", 0) if recipe else 0
    clip_end = recipe.get("end", 60) if recipe else 60
    result["metrics"]["mid_sentence"] = evaluate_mid_sentence_cuts(
        transcript, clip_start, clip_end
    )

    # Generate contact sheet
    if not args.no_contact_sheet:
        contact_path = Path(args.out) / f"contact_{clip_id}.jpg"
        if generate_contact_sheet(clip_path, str(contact_path)):
            result["contact_sheet"] = str(contact_path)

    logger.info(f"Completed: {clip_id}")
    # Generate summary for this clip
    from evaluate_clips.report import generate_clip_summary
    result["summary"] = generate_clip_summary(result["metrics"])
    return result


def find_clips(input_pattern: str, job_mode: bool = False) -> List[str]:
    """Find clip files to evaluate."""
    clips = []

    if job_mode:
        # Job mode: evaluate all clips in job directories
        for job_dir in glob.glob(input_pattern):
            job_path = Path(job_dir)
            if job_path.is_dir():
                for clip in job_path.glob("*.mp4"):
                    if "imported_video_clip" in clip.name or "clip_" in clip.name:
                        clips.append(str(clip))
    else:
        # Direct file pattern
        clips = glob.glob(input_pattern)

    # Filter to mp4 only
    clips = [c for c in clips if c.lower().endswith(".mp4")]
    return sorted(clips)


def main():
    parser = argparse.ArgumentParser(
        description="OpenShorts Clip Evaluation Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Evaluate all clips in imported_clips directory
  python evaluate_clips.py "output/imported_clips/*.mp4" --out evaluation_results/

  # Evaluate job directory (uses metadata/sidecars)
  python evaluate_clips.py "output/*/" --job-mode --out evaluation_results/

  # Quick mode (skip face detection)
  python evaluate_clips.py "*.mp4" --no-faces --out evaluation_results/

  # Generate only contact sheets
  python evaluate_clips.py "*.mp4" --contact-sheets-only --out contacts/
        """
    )

    parser.add_argument("input", help="Input pattern (glob) or job directory")
    parser.add_argument("--out", "-o", default="evaluation_results",
                        help="Output directory for reports (default: evaluation_results)")
    parser.add_argument("--job-mode", "-j", action="store_true",
                        help="Input is job directory pattern, evaluate all clips inside")
    parser.add_argument("--no-faces", action="store_true",
                        help="Skip face detection (faster)")
    parser.add_argument("--no-metadata", action="store_true",
                        help="Skip loading recipe/layout/transcript metadata")
    parser.add_argument("--no-contact-sheet", action="store_true",
                        help="Skip contact sheet generation")
    parser.add_argument("--contact-sheets-only", action="store_true",
                        help="Generate only contact sheets, skip metrics")
    parser.add_argument("--sample-frames", type=int, default=30,
                        help="Number of frames to sample for visual metrics (default: 30)")
    parser.add_argument("--sample-rate", type=int, default=5,
                        help="Effective sample rate in fps (default: 5)")
    parser.add_argument("--face-conf", type=float, default=0.3,
                        help="YOLO confidence threshold for face detection (default: 0.3)")
    parser.add_argument("--workers", "-w", type=int, default=4,
                        help="Parallel workers (default: 4)")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Verbose logging")

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Find clips
    clips = find_clips(args.input, args.job_mode)
    if not clips:
        logger.error(f"No clips found matching: {args.input}")
        sys.exit(1)

    logger.info(f"Found {len(clips)} clip(s) to evaluate")

    # Load YOLO model
    model = None if args.no_faces or args.contact_sheets_only else load_yolo_model()

    # Evaluate clips
    all_results = []

    if args.contact_sheets_only:
        # Just generate contact sheets
        for clip_path in clips:
            clip_id = Path(clip_path).stem
            contact_path = Path(args.out) / f"contact_{clip_id}.jpg"
            if generate_contact_sheet(clip_path, str(contact_path)):
                logger.info(f"Contact sheet: {contact_path}")
    else:
        # Full evaluation
        if args.workers > 1 and len(clips) > 1:
            with ThreadPoolExecutor(max_workers=args.workers) as executor:
                futures = {executor.submit(evaluate_single_clip, c, model, args): c for c in clips}
                for future in as_completed(futures):
                    try:
                        result = future.result()
                        all_results.append(result)
                    except Exception as e:
                        clip = futures[future]
                        logger.error(f"Failed to evaluate {clip}: {e}")
        else:
            for clip_path in clips:
                try:
                    result = evaluate_single_clip(clip_path, model, args)
                    all_results.append(result)
                except Exception as e:
                    logger.error(f"Failed to evaluate {clip_path}: {e}")

        # Write reports
        if all_results:
            Path(args.out).mkdir(parents=True, exist_ok=True)

            for result in all_results:
                write_json_report(result["clip_id"], result["metrics"], args.out)

            write_csv_summary(all_results, args.out)
            write_warnings_log(all_results, args.out)

            # Print summary
            print("\n" + "="*60)
            print("EVALUATION SUMMARY")
            print("="*60)
            for result in all_results:
                summary = result.get("summary", {})
                print(f"\n{result['clip_id']}:")
                print(f"  Overall Score: {summary.get('overall_score', 0):.1f}%")
                print(f"  Passed: {summary.get('passed_checks', 0)}/{summary.get('total_checks', 0)}")
                if summary.get("critical_issues"):
                    for issue in summary["critical_issues"]:
                        print(f"  ❌ {issue}")

            print(f"\nReports saved to: {args.out}/")
            print(f"  - evaluation_<clip_id>.json (per clip)")
            print(f"  - evaluation_summary.csv (comparison)")
            print(f"  - evaluation_warnings.log (all warnings)")
            if not args.no_contact_sheet:
                print(f"  - contact_<clip_id>.jpg (contact sheets)")


if __name__ == "__main__":
    main()