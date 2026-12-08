# OpenShorts Evaluation Framework Proposal

Measure clip quality across 10 metrics + contact sheets + JSON/CSV reports before implementing refactoring improvements.

---

## Baseline Sample Clips

Found **10 sample clips** (5 per job directory) in `output/imported_clips/` and two job directories. All are 60s vertical clips from imported sources.

- `output/imported_clips/imported_video_clip_1-5.mp4` (5 clips, ~18-23 MB each)
- `output/030cd911-.../imported_video_clip_1-5.mp4` (duplicate set with metadata)
- `output/1caef594-.../imported_video_clip_1-5.mp4` (duplicate set with metadata)

---

## 10 Metrics to Measure

| # | Metric | Description | Reliability |
|---|--------|-------------|-------------|
| 1 | **Clip Duration** | Actual vs target duration; detect mid-sentence cuts via transcript alignment | ✅ Reliable |
| 2 | **Resolution & Aspect Ratio** | Verify 1080×1920 (9:16); detect letterboxing/pillarboxing | ✅ Reliable |
| 3 | **Audio Loudness (LUFS)** | EBU R128 integrated loudness; true peak; target -14 LUFS for platforms | ✅ Reliable |
| 4 | **Layout Per Scene** | Classify: TRACK/SPLIT/PANEL/GENERAL/SCREENCAST/INSET/WIDE/ALTERNATE | ⚠️ Needs layout_ranges.json sidecar |
| 5 | **Face Visibility %** | Frames with ≥1 face detected (MediaPipe/YOLO); track per-person | ⚠️ GPU-dependent; sample frames |
| 6 | **Subject Height %** | Bbox height / frame height; ideal 60-80% for solo speakers | ⚠️ Needs face detection per frame |
| 7 | **Crop Stability (Jitter)** | Frame-to-frame crop center delta (px); smoothed cameraman target vs actual | ✅ Reliable from recipe |
| 8 | **Hook Positioning** | Hook bbox vs safe zones (top 15%, bottom 20%, sides 10%); overlap with faces/captions | ⚠️ Needs hook overlay detection |
| 9 | **Caption Safe Zone** | Caption bbox vs platform safe zones (TikTok/IG/YS); ASS alignment `{\an5}` on SPLIT seams | ⚠️ Needs subtitle parsing |
| 10 | **Mid-Sentence Cuts** | Clip boundaries vs word timestamps; gap < 0.3s = potential mid-word cut | ℹ️ Needs transcript alignment |

---

## Proposed Architecture

### Phase 1: Core Evaluation Module (`evaluate_clips.py`)

Single Python script using existing dependencies (OpenCV, ffprobe, MediaPipe/YOLO, faster-whisper). No new heavy deps.

```
evaluate_clips/
├── evaluate_clips.py          # Main CLI entry point
├── metrics/
│   ├── __init__.py
│   ├── duration.py            # Clip duration, mid-sentence cuts
│   ├── resolution.py          # Resolution, aspect ratio, letterboxing
│   ├── loudness.py            # EBU R128 via ffmpeg loudnorm stats
│   ├── layout.py              # Layout classification from recipe/sidecar
│   ├── face_visibility.py     # Face detection % (sampled frames)
│   ├── subject_height.py      # Subject bbox height ratio
│   ├── crop_stability.py      # Jitter from recipe camera path
│   ├── hook_position.py       # Hook overlay safe zone check
│   └── caption_position.py    # Subtitle safe zone check (ASS/SRT parse)
├── contact_sheet.py           # 6-frame contact sheet generator
├── report.py                  # JSON + CSV report writers
└── utils.py                   # Shared: ffprobe, frame sampling, transcript loading
```

### Phase 2: Data Sources

| Metric | Primary Source | Fallback |
|--------|---------------|----------|
| Duration | ffprobe | Recipe `start`/`end` |
| Resolution | ffprobe | OpenCV |
| Loudness | ffmpeg `-af loudnorm=print_format=json` | — |
| Layout | `.layout.json` sidecar / recipe `layout_ranges` | Heuristic from face count |
| Face visibility | YOLO (existing `model` in main.py) | MediaPipe (patched) |
| Subject height | YOLO bbox | — |
| Crop stability | Recipe `camera_path` / `transforms` | Re-detect from frames |
| Hook position | Recipe `hook` + frame sampling | — |
| Caption position | Subtitle file (.ass/.srt) + layout_ranges | — |
| Mid-sentence cuts | Transcript `words.json` + clip boundaries | — |

### Phase 3: Outputs

- **JSON report** per clip: `evaluation_<clip_id>.json` with all 10 metrics + warnings
- **CSV summary**: `evaluation_summary.csv` comparing all clips side-by-side
- **Contact sheets**: `contact_<clip_id>.jpg` — 6 representative frames (0%, 20%, 40%, 60%, 80%, 100%)
- **Warnings log**: Metrics that couldn't be measured reliably (e.g., no transcript, no layout sidecar, no hook overlay)

---

## Files to Create / Modify

- **NEW:** `evaluate_clips/` package (7 metric modules + CLI + reporting)
- **NEW:** `evaluate_clips.py` entry point at repo root
- **MODIFY:** `requirements.txt` — add `pyloudnorm` (optional, for EBU R128) or use ffmpeg loudnorm
- **READ ONLY:** Existing pipeline modules (`reframe_v2.py`, `main.py`, `layout_ranges.py`, `subtitles.py`, `hooks.py`) for understanding data formats

---

## Known Limitations & Warnings

- **Face detection on GPU**: MediaPipe solutions module removed in ≥0.10.30; YOLO fallback works but is slower. Will sample every Nth frame (default: 5fps) to balance speed/accuracy.
- **Layout classification**: Requires `.layout.json` sidecar or recipe `layout_ranges`. Imported clips may lack this — will warn and use face-count heuristic (1 face=TRACK, 2=SPLIT, 3-4=PANEL, 0=GENERAL).
- **Hook position**: Only measurable if hook overlay was burned in. Can detect from recipe `hook` field if present.
- **Caption position**: Requires ASS/SRT sidecar. SPLIT layout needs `layout_ranges` for seam alignment check.
- **Mid-sentence cuts**: Needs transcript `words.json`. Imported clips have empty transcript — will warn.
- **Crop stability**: Best measured from recipe `camera_path`. Re-detecting from frames adds noise.

---

## CLI Usage

```bash
# Evaluate all clips in a directory
python evaluate_clips.py "output/imported_clips/*.mp4" --out evaluation_results/

# Evaluate specific job directory (uses metadata + sidecars)
python evaluate_clips.py "output/030cd911-*/" --job-mode --out evaluation_results/

# Quick mode: skip face detection (faster)
python evaluate_clips.py "*.mp4" --no-faces --out evaluation_results/

# Generate only contact sheets
python evaluate_clips.py "*.mp4" --contact-sheets-only --out contacts/
```

---

## Next Steps After Approval

1. Create `evaluate_clips/` package with all metric modules
2. Implement CLI with `argparse` and parallel processing
3. Run on the 10 baseline clips → save BEFORE results
4. Present BEFORE metrics (JSON + CSV + contact sheets)
5. Then proceed to incremental refactoring improvements with BEFORE/AFTER comparison