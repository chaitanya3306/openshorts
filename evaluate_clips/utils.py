"""
Shared utilities for clip evaluation.
"""
import subprocess
import json
import os
import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import logging

logger = logging.getLogger(__name__)


def run_ffprobe(video_path: str, show_entries: str = "format=duration:stream=width,height,codec_name,codec_type") -> Dict:
    """Run ffprobe and return parsed JSON."""
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", show_entries,
        "-of", "json",
        video_path
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            logger.warning(f"ffprobe failed for {video_path}: {result.stderr}")
            return {}
        return json.loads(result.stdout)
    except Exception as e:
        logger.warning(f"ffprobe error for {video_path}: {e}")
        return {}


def run_ffmpeg_loudness(video_path: str) -> Dict:
    """Run ffmpeg loudnorm filter to get EBU R128 loudness stats."""
    # Note: -v error suppresses loudnorm JSON output, so we omit it
    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-af", "loudnorm=I=-14:TP=-1:LRA=11:print_format=json",
        "-f", "null", "-"
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        # loudnorm prints JSON to stderr (mixed with progress output)
        stderr = result.stderr
        # Find the JSON object by matching braces
        start = stderr.find('{')
        if start >= 0:
            brace_count = 0
            end = start
            for i, ch in enumerate(stderr[start:], start):
                if ch == '{':
                    brace_count += 1
                elif ch == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end = i + 1
                        break
            json_str = stderr[start:end]
            return json.loads(json_str)
        return {}
    except json.JSONDecodeError as e:
        logger.warning(f"Failed to parse loudness JSON for {video_path}: {e}")
        return {}
    except Exception as e:
        logger.warning(f"Loudness analysis failed for {video_path}: {e}")
        return {}


def get_video_info(video_path: str) -> Dict:
    """Get comprehensive video info via ffprobe."""
    info = run_ffprobe(video_path, "format=duration,size,bit_rate:stream=width,height,codec_name,codec_type,r_frame_rate,avg_frame_rate")
    return info


def load_recipe(job_dir: str, clip_name: str) -> Optional[Dict]:
    """Load recipe JSON for a clip if it exists."""
    job_path = Path(job_dir)
    # Standard recipe files
    for recipe_file in job_path.glob("*recipe*.json"):
        try:
            with open(recipe_file) as f:
                recipe = json.load(f)
                if clip_name in str(recipe_file) or recipe.get("output") == clip_name:
                    return recipe
        except Exception:
            pass
    # Benchmark render_decisions files: {clip_stem}_render_decisions.json
    clip_stem = Path(clip_name).stem
    rd_file = job_path / f"{clip_stem}_render_decisions.json"
    if rd_file.exists():
        try:
            with open(rd_file) as f:
                rd = json.load(f)
                # Convert render_decisions format to recipe format
                # render_decisions has: start, end, layout, etc.
                if rd.get("scenes"):
                    # Use first scene as primary
                    scene = rd["scenes"][0]
                    return {
                        "start": scene.get("start_time", 0),
                        "end": scene.get("end_time", 0),
                        "layout": scene.get("layout", "unknown"),
                        "output": clip_name
                    }
        except Exception:
            pass
    return None


def load_layout_ranges(job_dir: str) -> Optional[Dict]:
    """Load layout_ranges.json sidecar if it exists."""
    layout_file = Path(job_dir) / "layout_ranges.json"
    if layout_file.exists():
        try:
            with open(layout_file) as f:
                return json.load(f)
        except Exception:
            pass
    return None


def load_transcript(job_dir: str) -> Optional[Dict]:
    """Load transcript words.json if it exists."""
    transcript_file = Path(job_dir) / "words.json"
    if transcript_file.exists():
        try:
            with open(transcript_file) as f:
                return json.load(f)
        except Exception:
            pass
    return None


def load_subtitles(job_dir: str, clip_name: str) -> Optional[str]:
    """Load subtitle file (ASS/SRT) for a clip if it exists."""
    job_path = Path(job_dir)
    clip_stem = Path(clip_name).stem
    for ext in [".ass", ".srt"]:
        sub_file = job_path / f"{clip_stem}{ext}"
        if sub_file.exists():
            return str(sub_file)
    return None


def sample_frames(video_path: str, num_frames: int = 30, max_frames: int = 60) -> List[np.ndarray]:
    """Sample frames evenly throughout the video."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return []

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames <= 0:
        cap.release()
        return []

    # Sample at most max_frames, evenly spaced
    sample_count = min(num_frames, total_frames, max_frames)
    indices = np.linspace(0, total_frames - 1, sample_count, dtype=int)

    frames = []
    for idx in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
        ret, frame = cap.read()
        if ret:
            frames.append(frame)
    cap.release()
    return frames


def get_frame_at(video_path: str, timestamp: float) -> Optional[np.ndarray]:
    """Get a single frame at a specific timestamp (seconds)."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return None
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_num = int(timestamp * fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
    ret, frame = cap.read()
    cap.release()
    return frame if ret else None


def parse_ass_subtitles(ass_path: str) -> List[Dict]:
    """Parse ASS subtitle file into list of events with timing and position."""
    events = []
    try:
        with open(ass_path, 'r', encoding='utf-8-sig') as f:
            content = f.read()
        # Simple ASS parser for dialogue lines
        in_events = False
        format_line = None
        for line in content.split('\n'):
            line = line.strip()
            if line == "[Events]":
                in_events = True
                continue
            if in_events and line.startswith("Format:"):
                format_line = line[7:].strip()
                continue
            if in_events and line.startswith("Dialogue:"):
                parts = line[9:].split(',', 9)
                if format_line:
                    fmt = [f.strip() for f in format_line.split(',')]
                    event = dict(zip(fmt, parts))
                    events.append(event)
    except Exception as e:
        logger.warning(f"Failed to parse ASS subtitles: {e}")
    return events


def parse_srt_subtitles(srt_path: str) -> List[Dict]:
    """Parse SRT subtitle file into list of events."""
    events = []
    try:
        with open(srt_path, 'r', encoding='utf-8-sig') as f:
            content = f.read()
        blocks = content.strip().split('\n\n')
        for block in blocks:
            lines = block.strip().split('\n')
            if len(lines) >= 3:
                # Parse timestamp line
                time_line = lines[1]
                if ' --> ' in time_line:
                    start_str, end_str = time_line.split(' --> ')
                    text = '\n'.join(lines[2:])
                    events.append({
                        'start': parse_srt_time(start_str),
                        'end': parse_srt_time(end_str),
                        'text': text
                    })
    except Exception as e:
        logger.warning(f"Failed to parse SRT subtitles: {e}")
    return events


def parse_srt_time(time_str: str) -> float:
    """Parse SRT timestamp (HH:MM:SS,mmm) to seconds."""
    time_str = time_str.strip().replace(',', '.')
    parts = time_str.split(':')
    return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])


def find_job_dir_for_clip(clip_path: str) -> Optional[str]:
    """Find the job directory that contains metadata for this clip."""
    clip_path = Path(clip_path)
    # Check parent directory
    parent = clip_path.parent
    # Standard structure: imported_video_metadata.json
    metadata_file = parent / "imported_video_metadata.json"
    if metadata_file.exists():
        return str(parent)
    # Benchmark structure: {parent_name}_metadata.json (e.g., 01/01_metadata.json)
    benchmark_meta = parent / f"{parent.name}_metadata.json"
    if benchmark_meta.exists():
        return str(parent)
    # Check for recipe/layout files (standard)
    for pattern in ["*recipe*.json", "layout_ranges.json", "words.json"]:
        if list(parent.glob(pattern)):
            return str(parent)
    # Check for benchmark per-clip layout sidecars and render decisions
    for pattern in ["*_clip_*.mp4.layout.json", "*_render_decisions.json"]:
        if list(parent.glob(pattern)):
            return str(parent)
    return None


def get_clip_metadata(job_dir: str, clip_name: str) -> Dict:
    """Get all available metadata for a clip from its job directory."""
    job_path = Path(job_dir)
    metadata = {}

    # Load imported_video_metadata.json (standard)
    meta_file = job_path / "imported_video_metadata.json"
    if meta_file.exists():
        try:
            with open(meta_file) as f:
                data = json.load(f)
                for short in data.get("shorts", []):
                    if Path(short.get("video_url", "")).name == clip_name:
                        metadata["imported_meta"] = short
                        break
        except Exception:
            pass

    # Load benchmark metadata: {parent_name}_metadata.json (e.g., 01/01_metadata.json)
    benchmark_meta = job_path / f"{job_path.name}_metadata.json"
    if benchmark_meta.exists() and "imported_meta" not in metadata:
        try:
            with open(benchmark_meta) as f:
                data = json.load(f)
                # Match clip by start/end time or index
                clip_stem = Path(clip_name).stem
                # Extract clip index from name like "01_clip_1" or "subtitled_..._01_clip_1"
                import re
                clip_idx_match = re.search(r'clip_(\d+)', clip_stem)
                if clip_idx_match:
                    clip_idx = int(clip_idx_match.group(1)) - 1
                    shorts = data.get("shorts", [])
                    if 0 <= clip_idx < len(shorts):
                        metadata["imported_meta"] = shorts[clip_idx]
                        # Also load full transcript from benchmark metadata
                        metadata["transcript"] = data.get("transcript", {})
        except Exception:
            pass

    # Load recipe (standard or from render_decisions)
    metadata["recipe"] = load_recipe(job_dir, clip_name)

    # Load layout ranges (standard sidecar or benchmark per-clip sidecar)
    metadata["layout_ranges"] = load_layout_ranges(job_dir)
    if not metadata["layout_ranges"]:
        # Try benchmark per-clip layout sidecar: {clip_stem}.layout.json
        clip_stem = Path(clip_name).stem
        layout_sidecar = job_path / f"{clip_stem}.layout.json"
        if layout_sidecar.exists():
            try:
                with open(layout_sidecar) as f:
                    metadata["layout_ranges"] = json.load(f)
            except Exception:
                pass

    # Load transcript (already loaded from benchmark metadata above)
    if "transcript" not in metadata:
        metadata["transcript"] = load_transcript(job_dir)

    # Load subtitles
    metadata["subtitles_path"] = load_subtitles(job_dir, clip_name)

    return metadata


def detect_faces_yolo(frames: List[np.ndarray], model, conf: float = 0.3) -> List[List[Dict]]:
    """Detect faces in frames using YOLO model."""
    all_detections = []
    for frame in frames:
        try:
            # Convert BGR to RGB for YOLO
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = model(rgb, conf=conf, verbose=False)
            detections = []
            for r in results:
                for box in r.boxes:
                    cls = int(box.cls[0]) if box.cls is not None else -1
                    # YOLOv8 COCO: class 0 = person
                    if cls == 0:
                        xyxy = box.xyxy[0].cpu().numpy()
                        conf_val = float(box.conf[0]) if box.conf is not None else 0
                        detections.append({
                            "bbox": xyxy.tolist(),  # [x1, y1, x2, y2]
                            "confidence": conf_val,
                            "class": "person"
                        })
            all_detections.append(detections)
        except Exception as e:
            logger.warning(f"YOLO detection failed on frame: {e}")
            all_detections.append([])
    return all_detections


def calculate_bbox_height_ratio(bbox: List[float], frame_height: int) -> float:
    """Calculate bbox height as percentage of frame height."""
    y1, y2 = bbox[1], bbox[3]
    return (y2 - y1) / frame_height


def calculate_bbox_center(bbox: List[float]) -> Tuple[float, float]:
    """Calculate center point of bbox."""
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / 2, (y1 + y2) / 2)


def bbox_overlaps(bbox1: List[float], bbox2: List[float], threshold: float = 0.1) -> bool:
    """Check if two bboxes overlap significantly."""
    x1_min, y1_min, x1_max, y1_max = bbox1
    x2_min, y2_min, x2_max, y2_max = bbox2

    inter_xmin = max(x1_min, x2_min)
    inter_ymin = max(y1_min, y2_min)
    inter_xmax = min(x1_max, x2_max)
    inter_ymax = min(y1_max, y2_max)

    if inter_xmax <= inter_xmin or inter_ymax <= inter_ymin:
        return False

    inter_area = (inter_xmax - inter_xmin) * (inter_ymax - inter_ymin)
    area1 = (x1_max - x1_min) * (y1_max - y1_min)
    area2 = (x2_max - x2_min) * (y2_max - y2_min)

    return inter_area / min(area1, area2) > threshold