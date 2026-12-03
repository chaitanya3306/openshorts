#!/usr/bin/env python3
"""
Benchmark video registry — scans BENCHMARK_DIR/videos for video files,
runs ffprobe on each, writes evaluation/benchmark/manifest.csv.
Re-runs never overwrite manually-filled columns.
"""
import os
import csv
import json
import hashlib
import subprocess
import re
from pathlib import Path
from typing import Dict, Any, List, Optional

BENCHMARK_DIR = Path(os.environ.get("BENCHMARK_DIR", r"C:\openshorts_benchmark"))
VIDEOS_DIR = BENCHMARK_DIR / "videos"
MANIFEST_PATH = Path(__file__).parent / "manifest.csv"
GROUND_TRUTH_DIR = Path(__file__).parent / "ground_truth"

# Supported extensions (case-insensitive)
VIDEO_EXTS = {".mp4", ".webm", ".mkv", ".mov"}

# Columns that are auto-generated (can be overwritten on re-run)
AUTO_COLUMNS = {
    "id", "filename", "duration_s", "resolution", "fps",
    "video_codec", "audio_codec", "audio_channels", "bitrate",
    "file_size", "sha256", "flags"
}

# Columns that are manual (never overwritten)
MANUAL_COLUMNS = {"type", "source_url", "license", "notes"}

ALL_COLUMNS = [
    "id", "filename", "type", "source_url", "license",
    "duration_s", "resolution", "fps", "video_codec",
    "audio_codec", "audio_channels", "bitrate", "file_size",
    "sha256", "flags", "notes"
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def ffprobe(path: Path) -> Dict[str, Any]:
    """Run ffprobe and return parsed JSON."""
    cmd = [
        "ffprobe", "-v", "error", "-show_entries",
        "stream=index,codec_type,codec_name,width,height,r_frame_rate,channels,bit_rate",
        "-show_entries", "format=duration,size,bit_rate",
        "-of", "json", str(path)
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def parse_fps(r_frame_rate: str) -> float:
    """Parse '30000/1001' -> 29.97"""
    try:
        num, den = r_frame_rate.split("/")
        return float(num) / float(den)
    except (ValueError, ZeroDivisionError):
        return 0.0


def extract_leading_id(filename: str) -> Optional[str]:
    """Extract leading number from filename (e.g., '03_podcast.mp4' -> '03').
    Returns None if no leading number found."""
    match = re.match(r'^(\d{2,})_', filename)
    return match.group(1) if match else None


def guess_type(filename: str) -> str:
    """Heuristic type guess from filename."""
    name = filename.lower()
    if any(k in name for k in ["podcast", "interview", "panel", "talk", "debate"]):
        return "podcast (unverified)"
    if any(k in name for k in ["standup", "comedy", "joke"]):
        return "standup (unverified)"
    if any(k in name for k in ["gaming", "gameplay", "letplay", "twitch", "stream"]):
        return "gaming (unverified)"
    if any(k in name for k in ["vlog", "daily", "life"]):
        return "vlog (unverified)"
    if any(k in name for k in ["tutorial", "howto", "guide", "learn", "course"]):
        return "tutorial (unverified)"
    return "unknown (unverified)"


def analyze_video(path: Path) -> Dict[str, Any]:
    """Extract all metadata from a video file."""
    probe = ffprobe(path)
    fmt = probe.get("format", {})
    streams = probe.get("streams", [])

    video_streams = [s for s in streams if s.get("codec_type") == "video"]
    audio_streams = [s for s in streams if s.get("codec_type") == "audio"]

    # Primary video stream (first)
    v = video_streams[0] if video_streams else {}
    a = audio_streams[0] if audio_streams else {}

    width = v.get("width", 0)
    height = v.get("height", 0)
    resolution = f"{width}x{height}" if width and height else "unknown"

    duration = float(fmt.get("duration", 0))
    fps = parse_fps(v.get("r_frame_rate", "0/1"))

    video_codec = v.get("codec_name", "unknown")
    audio_codec = a.get("codec_name", "none") if audio_streams else "none"
    audio_channels = a.get("channels", 0) if audio_streams else 0

    bitrate = int(fmt.get("bit_rate", 0)) or int(v.get("bit_rate", 0)) or 0
    file_size = int(fmt.get("size", 0)) or path.stat().st_size

    # Flags
    flags = []
    if not audio_streams:
        flags.append("no_audio")
    if duration < 300:  # 5 minutes
        flags.append("under_5min")
    if height < 720:
        flags.append("under_720p")

    return {
        "filename": path.name,
        "duration_s": round(duration, 3),
        "resolution": resolution,
        "fps": round(fps, 3),
        "video_codec": video_codec,
        "audio_codec": audio_codec,
        "audio_channels": audio_channels,
        "bitrate": bitrate,
        "file_size": file_size,
        "sha256": sha256_file(path),
        "flags": ";".join(flags) if flags else "",
        "type": guess_type(path.name),
        "source_url": "",
        "license": "",
        "notes": "",
    }


def load_existing_manifest() -> Dict[str, Dict[str, str]]:
    """Load existing manifest, return dict keyed by filename."""
    if not MANIFEST_PATH.exists():
        return {}
    existing = {}
    with open(MANIFEST_PATH, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            existing[row["filename"]] = row
    return existing


def find_video_files() -> List[Path]:
    """Find all video files with supported extensions (case-insensitive)."""
    files = []
    for ext in VIDEO_EXTS:
        files.extend(VIDEOS_DIR.glob(f"*{ext}"))
        files.extend(VIDEOS_DIR.glob(f"*{ext.upper()}"))
    # Deduplicate (case-insensitive filesystem might return both)
    seen = set()
    unique = []
    for f in files:
        key = f.name.lower()
        if key not in seen:
            seen.add(key)
            unique.append(f)
    return sorted(unique)


def main():
    if not VIDEOS_DIR.exists():
        print(f"Benchmark videos directory not found: {VIDEOS_DIR}")
        print(f"Set BENCHMARK_DIR env var (default: C:\\openshorts_benchmark)")
        exts_str = ", ".join(sorted(VIDEO_EXTS))
        print(f"Expected structure: {VIDEOS_DIR}/*.{{{exts_str}}}")
        # Create empty manifest with headers
        MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(MANIFEST_PATH, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(ALL_COLUMNS)
        print(f"Created empty manifest: {MANIFEST_PATH}")
        return

    existing = load_existing_manifest()
    video_files = find_video_files()

    if not video_files:
        exts_str = ", ".join(sorted(VIDEO_EXTS))
        print(f"No video files found in {VIDEOS_DIR} (searched: {exts_str})")
        MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(MANIFEST_PATH, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(ALL_COLUMNS)
        print(f"Created empty manifest: {MANIFEST_PATH}")
        return

    rows = []
    skipped = 0
    for path in video_files:
        vid_id = extract_leading_id(path.name)
        if not vid_id:
            print(f"  SKIP: {path.name} — no leading number (e.g., '03_name.mp4')")
            skipped += 1
            continue

        print(f"Processing: {path.name} (id={vid_id})")
        try:
            data = analyze_video(path)
            data["id"] = vid_id

            # Preserve manual columns from existing manifest (matched by filename)
            if path.name in existing:
                for col in MANUAL_COLUMNS:
                    if existing[path.name].get(col):
                        data[col] = existing[path.name][col]

            rows.append(data)
        except subprocess.CalledProcessError as e:
            print(f"  ffprobe failed: {e.stderr}")
            rows.append({
                "id": vid_id,
                "filename": path.name,
                "type": "error (unverified)",
                "source_url": "",
                "license": "",
                "duration_s": 0,
                "resolution": "error",
                "fps": 0,
                "video_codec": "error",
                "audio_codec": "error",
                "audio_channels": 0,
                "bitrate": 0,
                "file_size": path.stat().st_size,
                "sha256": sha256_file(path),
                "flags": "ffprobe_failed",
                "notes": f"ffprobe error: {e.stderr[:200]}",
            })
        except Exception as e:
            print(f"  Error: {e}")
            rows.append({
                "id": vid_id,
                "filename": path.name,
                "type": "error (unverified)",
                "source_url": "",
                "license": "",
                "duration_s": 0,
                "resolution": "error",
                "fps": 0,
                "video_codec": "error",
                "audio_codec": "error",
                "audio_channels": 0,
                "bitrate": 0,
                "file_size": path.stat().st_size,
                "sha256": sha256_file(path),
                "flags": "processing_error",
                "notes": str(e)[:200],
            })

    # Write manifest
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ALL_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    # Print summary
    print(f"\nManifest written: {MANIFEST_PATH}")
    print(f"{len(rows)} video(s) processed, {skipped} skipped (no leading number)")
    for r in rows:
        flag_str = f" [{r['flags']}]" if r['flags'] else ""
        print(f"  {r['id']}  {r['filename']}  {r['duration_s']:.1f}s  {r['resolution']}  {r['type']}{flag_str}")


if __name__ == "__main__":
    main()