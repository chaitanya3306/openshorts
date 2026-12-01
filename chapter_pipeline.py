#!/usr/bin/env python3
"""
Chapter-aware OpenShorts pipeline for long videos.
- Extracts chapters from YouTube
- Downloads each chapter as separate segment
- Runs OpenShorts on each segment
- Collects and ranks all clips
"""

import os
import sys
import json
import subprocess
import argparse
from pathlib import Path
from typing import List, Dict, Optional
import shutil


def extract_chapters(url: str) -> List[Dict]:
    """Get chapter list from YouTube video."""
    cmd = [
        "yt-dlp",
        "--print-json",
        "--skip-download",
        url
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"yt-dlp failed: {result.stderr}")

    info = json.loads(result.stdout.strip())
    chapters = info.get("chapters", [])

    if not chapters:
        print("⚠️ No chapters found in video")
        return []

    print(f"📚 Found {len(chapters)} chapters:")
    for i, ch in enumerate(chapters):
        start = ch.get("start_time", 0)
        end = ch.get("end_time", 0)
        dur = end - start
        print(f"  {i+1}. {ch['title']}  ({format_time(start)} - {format_time(end)}, {dur/60:.1f} min)")

    return chapters


def format_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def download_chapter(url: str, chapter: Dict, output_dir: Path, idx: int) -> Optional[Path]:
    """Download a single chapter as MP4."""
    start = chapter.get("start_time", 0)
    end = chapter.get("end_time", 0)
    title = chapter.get("title", f"chapter_{idx}").replace("/", "_").replace("\\", "_")

    # Sanitize filename
    safe_title = "".join(c for c in title if c.isalnum() or c in " -_").strip()[:80]
    outtmpl = str(output_dir / f"{idx:02d}_{safe_title}.%(ext)s")

    # yt-dlp section syntax: *START-END (seconds)
    section = f"*{int(start)}-{int(end)}"

    cmd = [
        "yt-dlp",
        "--download-sections", section,
        "-f", "bestvideo[vcodec^=avc1][height<=1080]+bestaudio/best[height<=1080]",
        "--merge-output-format", "mp4",
        "-o", outtmpl,
        url
    ]

    print(f"\n📥 Downloading chapter {idx}: {title} ({format_time(start)}-{format_time(end)})")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"❌ Download failed: {result.stderr}")
        return None

    # Find the downloaded file
    for f in output_dir.glob(f"{idx:02d}_{safe_title}.*"):
        if f.suffix in [".mp4", ".mkv", ".webm"]:
            print(f"✅ Saved: {f.name} ({f.stat().st_size/1e6:.1f} MB)")
            return f

    return None


def run_openshorts_on_segment(video_path: Path, output_base: Path, gemini_key: str,
                               whisper_model: str = "medium", extra_args: List[str] = None) -> List[Path]:
    """Run main.py on a single video segment."""
    segment_out = output_base / video_path.stem
    segment_out.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["GEMINI_API_KEY"] = gemini_key
    env["WHISPER_MODEL"] = whisper_model
    env["MAX_CONCURRENT_JOBS"] = "1"
    env["FFMPEG_THREADS"] = "4"
    env["JOB_NVENC_SLOTS"] = "2"

    cmd = [
        sys.executable, "main.py",
        "-i", str(video_path),
        "-o", str(segment_out),
        "--format", "auto",
        "--keep-original"
    ]
    if extra_args:
        cmd.extend(extra_args)

    print(f"🚀 Processing: {video_path.name}")
    print(f"   Output: {segment_out}")

    result = subprocess.run(cmd, capture_output=False, text=True, env=env)

    if result.returncode != 0:
        print(f"❌ Processing failed for {video_path.name}")
        return []

    # Collect subtitled+hooked clips
    clips = list(segment_out.glob("subtitled*_hooked*.mp4"))
    print(f"✅ Generated {len(clips)} clips from {video_path.name}")
    return clips


def collect_all_clips(output_base: Path, top_n: int = 15) -> List[Path]:
    """Gather all clips from all segments, return top N by filename timestamp (proxy for score)."""
    all_clips = list(output_base.rglob("subtitled*_hooked*.mp4"))

    if not all_clips:
        return []

    # Sort by the timestamp in filename (subtitled_<timestamp>_hooked_<timestamp>_...)
    # Higher timestamp = later chapter = not necessarily better, but we'll just take all
    # For true ranking, we'd need to parse the Gemini scores from logs
    all_clips.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    print(f"\n📦 Total clips generated: {len(all_clips)}")
    print(f"🏆 Top {top_n} clips:")
    for i, clip in enumerate(all_clips[:top_n]):
        size = clip.stat().st_size / 1e6
        print(f"  {i+1}. {clip.relative_to(output_base)}  ({size:.1f} MB)")

    return all_clips[:top_n]


def create_final_zip(clips: List[Path], zip_path: Path):
    """Package top clips into a zip for download."""
    import zipfile
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for clip in clips:
            arcname = clip.name
            zf.write(clip, arcname)
    print(f"\n📦 Created zip: {zip_path} ({zip_path.stat().st_size/1e6:.1f} MB)")


def main():
    parser = argparse.ArgumentParser(description="Chapter-aware OpenShorts pipeline for long videos")
    parser.add_argument("url", help="YouTube URL (with chapters preferred)")
    parser.add_argument("-o", "--output", default="chapter_output", help="Output directory")
    parser.add_argument("--gemini-key", required=True, help="Gemini API key (or set GEMINI_API_KEY env)")
    parser.add_argument("--whisper-model", default="medium", choices=["tiny", "small", "medium", "large-v3"])
    parser.add_argument("--top-n", type=int, default=15, help="Number of top clips to package")
    parser.add_argument("--skip-download", action="store_true", help="Use existing downloaded chapters")
    parser.add_argument("--chapters-json", help="Path to chapters JSON (skip extraction)")
    parser.add_argument("--extra-args", nargs="*", default=[], help="Extra args passed to main.py")
    args = parser.parse_args()

    gemini_key = args.gemini_key or os.environ.get("GEMINI_API_KEY")
    if not gemini_key:
        print("❌ Gemini API key required (--gemini-key or GEMINI_API_KEY env)")
        sys.exit(1)

    output_base = Path(args.output).resolve()
    output_base.mkdir(parents=True, exist_ok=True)
    segments_dir = output_base / "segments"
    segments_dir.mkdir(exist_ok=True)

    print(f"🎬 Chapter-aware pipeline for: {args.url}")
    print(f"📁 Output: {output_base}")

    # 1. Get chapters
    if args.chapters_json:
        with open(args.chapters_json) as f:
            chapters = json.load(f)
        print(f"📚 Loaded {len(chapters)} chapters from {args.chapters_json}")
    else:
        chapters = extract_chapters(args.url)

    if not chapters:
        print("❌ No chapters found. Cannot proceed.")
        print("   Options:")
        print("   - Use a video with chapters")
        print("   - Manually create chapters.json with start_time/end_time/title")
        sys.exit(1)

    # 2. Download each chapter (or use existing)
    segment_files = []
    if not args.skip_download:
        for idx, ch in enumerate(chapters, 1):
            video_file = download_chapter(args.url, ch, segments_dir, idx)
            if video_file:
                segment_files.append((video_file, ch))
            else:
                print(f"⚠️ Skipping chapter {idx} (download failed)")
    else:
        # Find existing segment files
        for idx, ch in enumerate(chapters, 1):
            title = ch.get("title", f"chapter_{idx}").replace("/", "_").replace("\\", "_")
            safe_title = "".join(c for c in title if c.isalnum() or c in " -_").strip()[:80]
            matches = list(segments_dir.glob(f"{idx:02d}_{safe_title}.*"))
            if matches:
                segment_files.append((matches[0], ch))

    if not segment_files:
        print("❌ No segments to process")
        sys.exit(1)

    print(f"\n📦 Processing {len(segment_files)} segments...")

    # 3. Run OpenShorts on each segment
    all_clips = []
    for video_file, chapter in segment_files:
        clips = run_openshorts_on_segment(
            video_file, output_base, gemini_key,
            args.whisper_model, args.extra_args
        )
        all_clips.extend(clips)

    if not all_clips:
        print("❌ No clips generated from any segment")
        sys.exit(1)

    # 4. Collect top clips
    top_clips = collect_all_clips(output_base, args.top_n)

    # 5. Create zip
    zip_path = output_base / "top_clips.zip"
    create_final_zip(top_clips, zip_path)

    print(f"\n✅ DONE!")
    print(f"   All clips: {output_base}")
    print(f"   Top {len(top_clips)} clips zip: {zip_path}")
    print(f"\n📥 Download {zip_path.name} from Kaggle Output tab")


if __name__ == "__main__":
    main()