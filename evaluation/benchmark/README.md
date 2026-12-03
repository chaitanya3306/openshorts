# Benchmark Video Registry

**Location:** `C:\openshorts_benchmark\videos\` (outside repo, outside OneDrive)

This directory is **never copied into the repo**. The registry script reads from it and writes only `evaluation/benchmark/manifest.csv`.

---

## Supported Extensions

| Extension | Case-Insensitive |
|-----------|------------------|
| `.mp4` | ✓ |
| `.webm` | ✓ |
| `.mkv` | ✓ |
| `.mov` | ✓ |

---

## Filename Convention (Required)

Each video file **must** start with a 2+ digit number followed by underscore:

```
01_podcast_3p_roundtable.mp4   ✓  id="01"
02_standup_comedy_set.webm     ✓  id="02"
03_gaming_highlights.mkv       ✓  id="03"
04_talk_show.mov               ✓  id="04"
podcast.mp4                    ✗  SKIPPED — no leading number
1_intro.mp4                    ✗  SKIPPED — need 2+ digits
```

The leading number becomes the `id` column in the manifest and the `video_id` in ground truth.

---

## Quick Start

```bash
# 1. Place your benchmark video files in:
#    C:\openshorts_benchmark\videos\
#    (following the filename convention above; any supported extension)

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
| `id` | leading number from filename (e.g., "03") | Yes |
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
| `sha256` | computed (full 64-char hex) | Yes |
| `flags` | auto-detected | Yes |
| `notes` | empty | **No** (manual) |

**Manual columns (`type`, `source_url`, `license`, `notes`) are never overwritten.** Re-run `register.py` freely — your annotations persist.

**Re-matching is by `filename`, not `id`.** If you rename a file, it will be treated as new (manual columns won't carry over). Keep filenames stable.

---

## Flags (Auto-Detected)

| Flag | Condition |
|------|-----------|
| `no_audio` | No audio stream in file |
| `under_5min` | Duration < 300 seconds |
| `under_720p` | Height < 720 pixels |
| `ffprobe_failed` | ffprobe returned error |
| `processing_error` | Other script error |
| *(no flag)* | File skipped — no leading number in filename |

---

## Ground Truth Format

File: `evaluation/benchmark/ground_truth/good_clips_TEMPLATE.csv` (copy to `good_clips.csv` and edit)

| Column | Format | Example |
|--------|--------|---------|
| `video_id` | 2+ digit id from manifest (e.g., `01`, `03`) | `01` |
| `start` | `mm:ss` or `mm:ss.ms` | `01:30` or `01:30.500` |
| `end` | `mm:ss` or `mm:ss.ms` | `02:15` or `02:15.250` |
| `reason` | Free text describing why this segment is a "good clip" | `"Strong opening hook, clear punchline"` |

Time format: minutes:seconds (optional .milliseconds). No hours — clips are expected to be < 60 min.

**The template CSV has no comment lines** — all documentation is here in the README. The file parses as plain CSV.

---

## Requirements

- `ffprobe` in PATH (comes with FFmpeg)
- Python 3.8+

---

## Adding Videos

1. Drop video files (`.mp4`, `.webm`, `.mkv`, `.mov`) into `C:\openshorts_benchmark\videos\` using the filename convention (`NN_name.ext`)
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