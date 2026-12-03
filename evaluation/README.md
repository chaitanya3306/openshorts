# Evaluation Baseline Reproduction Guide

**Status:** NOT REPRODUCIBLE — source videos for all 5 baselines are MISSING.

This document records the exact commands that WOULD re-run a baseline IF the source were available.

---

## Required: Source Video

The 5 baseline clips (`imported_video_clip_1` through `_5`) were generated from a single source video uploaded/imported to the pipeline (job `030cd911-a4e2-4d1c-abdd-c58dfd8ebac2`). The original source file is **not present** in the repository.

To reproduce:
1. Obtain the original source video (YouTube URL or local file)
2. Place it at a known path, e.g., `./source_video.mp4`
3. Update the commands below with the actual source path

---

## Environment (from manifest.json)

```bash
# Core pipeline settings (matching bb875a8302f79e22246478df808f780a757accb7)
export PANEL_LAYOUT=1
export PANEL_TIGHTNESS=0.85
# NEIGHBOUR_GAP_FACTOR=0.9 is hardcoded in panel_layout.py:163
# PANEL_VERTICAL_BIAS=0.42 is hardcoded in panel_layout.py:172
export MAX_CONCURRENT_JOBS=1
export ASR_HOST_SLOTS=1
export JOB_NVENC_SLOTS=2
export GEMINI_MODEL=gemini-3.1-flash-lite
# Add your API keys:
# export GEMINI_API_KEY=...
# export ELEVENLABS_API_KEY=...  (if dubbing needed)
```

---

## Command to Re-run ONE Baseline Clip End-to-End

### Option A: Using the API (recommended, matches production)

```bash
# 1. Start the API server (engine + front)
cd C:/Users/shimp/OneDrive/Desktop/openshorts
docker compose up --build -d
# OR for local dev:
# uvicorn app:app --host 0.0.0.0 --port 8000

# 2. Submit job with the source video
# Replace SOURCE_PATH with your actual video file or YouTube URL
curl -X POST http://localhost:8000/api/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "source": "SOURCE_PATH",
    "options": {
      "min_clips": 5,
      "max_clips": 5,
      "target_duration_min": 15,
      "target_duration_max": 60,
      "layout_preference": "auto"
    }
  }'

# 3. Poll for completion
# Get job_id from step 2 response, then:
curl http://localhost:8000/api/jobs/JOB_ID/status

# 4. Download clips when status=completed
# Clip URLs will be in the job result
```

### Option B: Direct pipeline run (main.py)

```bash
# From repo root
cd C:/Users/shimp/OneDrive/Desktop/openshorts

# Run the full pipeline on a local source file
# This bypasses the API queue and runs in-process
python -m main \
  --source "SOURCE_PATH" \
  --output-dir "./output_repro" \
  --min-clips 5 \
  --max-clips 5 \
  --target-duration-min 15 \
  --target-duration-max 60 \
  --layout panel
```

### Option C: Using the eval_clips runner (for evaluation)

```bash
# If you have the source and want to re-evaluate
cd C:/Users/shimp/OneDrive/Desktop/openshorts
python evaluate_clips.py \
  --source "SOURCE_PATH" \
  --clips 5 \
  --output-dir "./evaluation/baseline_repro" \
  --manifest evaluation/manifest.json
```

---

## Expected Outputs (per manifest.json)

| Clip | Target Duration | Actual Duration (baseline) |
|------|----------------|---------------------------|
| 1 | 15-60s | 28.529s |
| 2 | 15-60s | 26.318s |
| 3 | 15-60s | 26.36s |
| 4 | 15-60s | 30.4s |
| 5 | 15-60s | 28.2s |

All clips: 1080×1920 (9:16), PANEL layout, -14 LUFS loudness, no subtitles/hooks.

---

## Verification Checklist

After re-run, compare against `evaluation/baseline_final/`:

- [ ] 5 clips generated, durations within ±2s of baseline
- [ ] All clips 1080×1920, aspect 0.5625
- [ ] Loudness ≈ -14 LUFS integrated
- [ ] Layout heuristic detects PANEL (3-5 faces max)
- [ ] Subject height metric shows ~35-37% avg (known PANEL limitation)
- [ ] `evaluate_clips.py` produces comparable scores

---

## Missing for Full Reproducibility

| Item | Status | Required For |
|------|--------|--------------|
| Source video file | ❌ MISSING | Any re-run |
| Per-scene layout_ranges | ❌ Not persisted | Layout verification |
| panel_geometry inputs | ❌ Not persisted | Upscale verification |
| Recipe (camera_path) | ❌ Not persisted | Crop stability metric |
| Transcript segments | ❌ Empty in metadata | Mid-sentence metric |
| Hook/subtitle data | ❌ None | Hook/caption metrics |

---

## Adding Persistence (Future)

To make future baselines fully reproducible, set:

```bash
export PERSIST_RENDER_DECISIONS=1
```

This will write `render_decisions.json` next to each clip containing:
- Per-scene layout decisions with start/end timestamps
- For PANEL scenes: panel_geometry inputs (centre, neighbour_gap) and outputs (crop_w, crop_h, upscale_factor)
- Full camera_path for crop stability measurement

Default is OFF to preserve current behavior and output bytes.