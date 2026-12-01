# OpenShorts on Kaggle - Production Setup Guide

## 🎯 Overview
This guide covers running the **complete OpenShorts pipeline** on Kaggle's free GPU (T4 × 2) to generate MotionMania-quality vertical shorts from long-form videos.

---

## 📋 Prerequisites

| Requirement | Details |
|-------------|---------|
| **Kaggle Account** | Free at kaggle.com |
| **GPU Quota** | 30 hours/week on T4 × 2 (free tier) |
| **Gemini API Key** | Free from [Google AI Studio](https://aistudio.google.com/apikey) |
| **Video Source** | Pre-downloaded MP4 (YouTube URLs blocked on Kaggle shared IPs) |

---

## ⚡ Quick Start (5 minutes)

### 1. Prepare Your Video (Local Machine)
```bash
# Install yt-dlp with cookies for age-restricted/private videos
pip install yt-dlp

# Download with cookies (Chrome/Firefox/Edge/Safari)
yt-dlp --cookies-from-browser chrome \
  -f "bestvideo[height<=1080]+bestaudio/best[height<=1080]" \
  --merge-output-format mp4 \
  -o video.mp4 \
  "YOUR_YOUTUBE_URL"
```

### 2. Upload to Kaggle Dataset
1. Go to [Kaggle Datasets](https://www.kaggle.com/datasets) → **New Dataset**
2. Upload `video.mp4` → **Private** dataset
3. Wait for processing
4. Copy the path: `/kaggle/input/your-username/your-dataset/video.mp4`

### 3. Configure Kaggle Notebook
1. **File** → **Import Notebook** → Select `openshorts_kaggle_production.ipynb`
2. **Settings** (⚙️) → **Accelerator** → **GPU T4 × 2** → **Save**
3. **Secrets** (🔒 icon) → **Add new secret**:
   - Name: `GEMINI_API_KEY`
   - Value: *your Gemini API key*
4. **Edit Cell 2** (CONFIGURATION):
   ```python
   VIDEO_PATH = "/kaggle/input/your-username/your-dataset/video.mp4"
   ```
5. **Run All** ▶️

### 4. Download Results
- **Output tab** (right panel) → `top_clips.zip` → **Download**
- Individual clips also in `/kaggle/working/clips/`

---

## 🔧 Configuration Options

### Core Settings (Cell 2)
| Variable | Default | Description |
|----------|---------|-------------|
| `VIDEO_PATH` | *required* | Path to your video in Kaggle dataset |
| `WHISPER_MODEL` | `medium` | `tiny` \| `small` \| `medium` \| `large-v3` |
| `TOP_N_CLIPS` | `15` | Number of clips in final zip |
| `START_TIME` / `END_TIME` | `None` | Optional: process only a segment (seconds) |

### Quality Settings
| Variable | Default | Description |
|----------|---------|-------------|
| `PRO_MODE` | `off` | `off` \| `suggest` \| `auto` — talking-head re-edit (CPU heavy) |
| `CLIP_MIN_SECONDS` | `15` | Minimum clip duration |
| `CLIP_MAX_SECONDS` | `60` | Maximum clip duration |

### Whisper Model Selection
| Model | VRAM | Speed | Accuracy | Best For |
|-------|------|-------|----------|----------|
| `tiny` | ~1 GB | ~30x realtime | Low | Quick tests |
| `small` | ~2 GB | ~15x realtime | Medium | Fast processing |
| `medium` | ~5 GB | ~8x realtime | **High** | **Recommended** |
| `large-v3` | ~10 GB | ~4x realtime | Highest | Maximum quality |

---

## 🎬 Pipeline Stages (What Happens)

```
Input Video
    │
    ▼
┌─────────────────────────────────────┐
│ 1. AUDIO EXTRACTION (ffmpeg)        │
│    - Early audio split for speed    │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ 2. TRANSCRIPTION (faster-whisper)   │
│    - GPU: CUDA + float16            │
│    - Word-level timestamps          │
│    - Language detection             │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ 3. SCENE DETECTION (TransNetV2)     │
│    - Content-aware boundaries       │
│    - Threshold: 0.4 (configurable)  │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ 4. LAYOUT PICKER (Gemini)           │
│    - 12 frames @ 1024px             │
│    - Chooses: TRACK/GENERAL/SPLIT/  │
│      SCREENCAST/WIDE/INSET          │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ 5. CLIP SELECTION (Gemini)          │
│    - Full transcript context        │
│    - Scores all windows globally    │
│    - Floor: min 2 clips, max 12     │
│    - Duration: 15-60s               │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ 6. REFRAME RENDER (NVENC GPU)       │
│    - TRACK: face-following crop     │
│    - GENERAL: blurred backdrop      │
│    - SPLIT: dual-speaker stack      │
│    - SCREENCAST: reading area crop  │
│    - NVENC hardware encoding        │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ 7. SUBTITLES + HOOKS                │
│    - Word-level karaoke (ASS)       │
│    - Viral hook overlay (Gemini)    │
│    - Burned into video (NVENC)      │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ 8. PRO MODE (optional)              │
│    - Silence removal                │
│    - Dynamic zoom/punch-in          │
│    - Background dimming             │
│    - Title cards                    │
└─────────────────────────────────────┘
    │
    ▼
Final Clips → ZIP → Download
```

---

## 🚨 Common Issues & Fixes

### ❌ "Video not found at /kaggle/input/..."
- **Cause**: Wrong path in `VIDEO_PATH`
- **Fix**: Check **Add Data** → your dataset → copy exact path

### ❌ "CUDA not available" / "NO GPU DETECTED"
- **Cause**: GPU not enabled in settings
- **Fix**: Settings (⚙️) → Accelerator → **GPU T4 × 2** → Save → Restart kernel

### ❌ "GEMINI_API_KEY not in secrets"
- **Cause**: Secret not added or wrong name
- **Fix**: Secrets (🔒) → Add new secret → Name: `GEMINI_API_KEY` (exact)

### ❌ "Gemini 503 UNAVAILABLE" (repeated)
- **Cause**: Kaggle shared IP rate limited
- **Fix**: Notebook has 10 retries with 15s→120s backoff. Wait or re-run.

### ❌ "mediapipe solutions not available"
- **Cause**: mediapipe ≥0.10.30 removed `solutions` module
- **Fix**: Notebook patches all 4 affected files automatically

### ❌ "PyAV metadata_errors"
- **Cause**: PyAV 19.0.2 doesn't support `metadata_errors` kwarg
- **Fix**: Notebook patches `transcribe_backends.py` automatically

### ❌ Out of VRAM / OOM
- **Cause**: Model too large for T4 (16 GB)
- **Fix**: Use `WHISPER_MODEL = "small"` or `medium` (not `large-v3`)

### ❌ "No clips generated"
- **Cause**: Video has little/no speech (music, gameplay only)
- **Fix**: Use video with clear commentary/tutorial/podcast content

---

## 📊 Performance Benchmarks (T4 × 2)

| Video Length | Whisper Model | Est. Time | VRAM Peak |
|--------------|---------------|-----------|-----------|
| 10 min | medium | 3-5 min | ~8 GB |
| 30 min | medium | 8-12 min | ~10 GB |
| 60 min | medium | 15-25 min | ~12 GB |
| 120 min | medium | 30-45 min | ~14 GB |

> **Tip**: For 2+ hour videos, set `START_TIME`/`END_TIME` to process in chunks.

---

## 🔄 Advanced: Processing Long Videos in Chapters

For videos >60 min, use chapter-aware processing:

1. Get timestamps from YouTube description (MM:SS or HH:MM:SS)
2. Use `kaggle_openshorts_complete.ipynb` (chapter-aware version)
3. Add manual chapters in `MANUAL_CHAPTERS` config
4. Each chapter processed independently → combined top clips

---

## 📁 Output Structure

```
/kaggle/working/
├── top_clips.zip          # ← DOWNLOAD THIS
├── clips/
│   ├── subtitled_..._hooked_..._clip_01.mp4
│   ├── subtitled_..._hooked_..._clip_02.mp4
│   └── ...
└── manifest.json          # Metadata: clip names, sizes, source info
```

---

## 💡 Pro Tips for MotionMania Quality

| Tip | Why |
|-----|-----|
| Use `WHISPER_MODEL = "medium"` | Best balance of accuracy/speed for Hindi/English |
| Enable `AUTO_HOOK = 1` | Gemini writes viral hook text overlays |
| Use videos with clear speech | Transcription quality = clip selection quality |
| Process 10-30 min segments | Long videos = more context for Gemini = better picks |
| Try `PRO_MODE = "auto"` on talking-head clips | Adds editor-style cuts, zoom, background dim |

---

## 🔐 Security Notes

- **Never commit** `GEMINI_API_KEY` to GitHub
- Kaggle Secrets are **encrypted at rest** and only available in your notebook
- Video datasets are **private by default** — only you can access
- Output in `/kaggle/working` persists only for the session — download before closing

---

## 🆘 Getting Help

| Issue | Where |
|-------|-------|
| Pipeline bugs | GitHub Issues: `chaitanyashimpi/openshorts` |
| Kaggle GPU quota | Kaggle → Settings → GPU quota |
| Gemini API errors | Google AI Studio → API Keys → Quota |
| yt-dlp download fails | Update yt-dlp: `pip install -U yt-dlp` |

---

## 📝 Version History

| Date | Version | Changes |
|------|---------|---------|
| 2026-12-01 | 1.0 | Initial production-ready notebook with all patches |

---

**Happy clipping! 🎬✨**