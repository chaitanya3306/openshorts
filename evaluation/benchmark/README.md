# Benchmark Video Registry

**Location:** `C:\openshorts_benchmark\videos\` (outside repo, outside OneDrive)

This directory is **never copied into the repo**. The registry script reads from it and writes only `evaluation/benchmark/manifest.csv`.

---

## Quick Start

```bash
# 1. Place your benchmark .mp4 files in:
#    C:\openshorts_benchmark\videos\

# 2. Run the registry (from repo root):
cd C:/Users/shimp/OneDrive/Desktop/openshorts
python evaluation/benchmark/register.py

# Or with custom benchmark directory:
set BENCHMARK_DIR=D:\my_benchmarks
python evaluation/benchmark/register.py
```

---

## Output: `evaluation/benchmark/manifest.csv`

| Column | Source | Overwrites on Re-run? |
|--------|--------|----------------------|
| `id` | sha256 prefix (12 chars) | Yes |
| `filename` | filesystem | Yes |
| `type` | heuristic from filename | **No** (manual) |
| `source_url` | empty | **No** (manual) |
| `license` | empty | **No** (manual) |
| `duration_s` | ffprobe | Yes |
| `resolution` | ffprobe | Yes |
| `fps` | ffprobe | Yes |
| `video_codec` | ffprobe | Yes |
| `audio_codec` | ffprobe | Yes |
| `audio_channels` | ffprobe | Yes |
| `bitrate` | ffprobe | Yes |
| `file_size` | filesystem | Yes |
| `sha256` | computed | Yes |
| `flags` | auto-detected | Yes |
| `notes` | empty | **No** (manual) |

**Manual columns (`type`, `source_url`, `license`, `notes`) are never overwritten.** Re-run `register.py` freely — your annotations persist.

---

## Flags (Auto-Detected)

| Flag | Condition |
|------|-----------|
| `no_audio` | No audio stream in file |
| `under_5min` | Duration < 300 seconds |
| `under_720p` | Height < 720 pixels |
| `ffprobe_failed` | ffprobe returned error |
| `processing_error` | Other script error |

---

## Ground Truth Format

File: `evaluation/benchmark/ground_truth/good_clips_TEMPLATE.csv` (copy to `good_clips.csv` and edit)

| Column | Format | Example |
|--------|--------|---------|
| `video_id` | 12-char id from manifest | `a1b2c3d4e5f6` |
| `start` | `mm:ss` or `mm:ss.ms` | `01:30` or `01:30.500` |
| `end` | `mm:ss` or `mm:ss.ms` | `02:15` or `02:15.250` |
| `reason` | Free text | `"Strong opening hook, clear punchline"` |

Time format: minutes:seconds (optional .milliseconds). No hours — clips are expected to be < 60 min.

---

## Requirements

- `ffprobe` in PATH (comes with FFmpeg)
- Python 3.8+

---

## Adding Videos

1. Drop `.mp4` files into `C:\openshorts_benchmark\videos\`
2. Run `python evaluation/benchmark/register.py`
3. Open `evaluation/benchmark/manifest.csv`
4. Fill in `type`, `source_url`, `license`, `notes` for each row
5. Copy `ground_truth/good_clips_TEMPLATE.csv` → `ground_truth/good_clips.csv`
6. Add known-good clip segments with timestamps and reasons

---

## Git Ignore

The following are gitignored (see repo root `.gitignore`):
- `C:\openshorts_benchmark\` (entire benchmark directory)
- `evaluation/benchmark/*.mp4`, `*.mov`, `*.mkv`, `*.webm`
- Any media files accidentally placed in the repo

The manifest CSV and ground truth templates **are tracked**.