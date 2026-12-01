# OpenShorts - Complete Deployment Guide

## 🎯 Overview

This guide covers **two deployment modes**:

| Mode | Use Case | Cost | Speed |
|------|----------|------|-------|
| **Kaggle Notebook** | Generate clips from long videos (6hr+) | Free (30 hrs/week GPU) | ~3-5 min per 10-min segment |
| **Local Docker** | Dashboard, editing, multi-platform posting | Free (your hardware) | Real-time editing |

**Recommended Workflow:**
1. 📹 **Kaggle** → Process long videos → Download `top_clips.zip`
2. 💻 **Local** → Import clips → Edit captions → Post to TikTok/IG/YT

---

## 📋 Prerequisites

### For Kaggle (GPU Processing)
- Kaggle account
- **Gemini API Key** (free): https://aistudio.google.com/apikey
- Add as Kaggle Secret named `GEMINI_API_KEY` (🔒 icon in notebook sidebar)

### For Local (Dashboard & Posting)
- Windows 10/11 with WSL2 **OR** Linux/macOS
- Docker Desktop
- NVIDIA GPU + drivers (for GPU transcription/encoding)
- **Gemini API Key** (same as above)
- Optional: ElevenLabs API key for dubbing

---

## 🚀 Quick Start: Kaggle (Clip Generation)

### 1. Create Kaggle Notebook
1. Go to https://kaggle.com → New Notebook
2. Settings (⚙️) → **Accelerator: GPU T4 × 2**
3. Copy `kaggle_openshorts_complete.ipynb` content into the notebook

### 2. Add Repository as Dataset
1. In notebook: **Add Data** (📁) → **Datasets** → Search `chaitanyashimpi33/openshorts-repo-zip`
2. Or upload your own repo zip as a private dataset

### 3. Add Secrets
- Click 🔒 (Secrets) → **Add new secret**
- Name: `GEMINI_API_KEY`
- Value: Your Gemini API key

### 4. Configure Video
Edit the `YOUTUBE_URL` and `MANUAL_CHAPTERS` in the notebook:
```python
YOUTUBE_URL = "https://www.youtube.com/watch?v=YOUR_VIDEO_ID"
MANUAL_CHAPTERS = [
    {"title": "Chapter 1", "start_time": 0, "end_time": 600},
    {"title": "Chapter 2", "start_time": 600, "end_time": 1800},
    # ... add timestamps from YouTube description
]
```

### 5. Run
- Click **Run All** (▶️)
- Wait ~10-30 minutes depending on video length
- Download `top_clips.zip` from **Output** tab (right panel)

---

## 🖥️ Quick Start: Local (Dashboard & Posting)

### Option A: Windows (with WSL2 - Recommended)

1. **Install prerequisites:**
   - Docker Desktop → Settings → **Use WSL 2 based engine**
   - WSL2: `wsl --install` (restart required)
   - NVIDIA drivers from https://nvidia.com/download

2. **Configure GPU in WSL:**
   ```bash
   # Inside WSL (Ubuntu):
   curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
   curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | \
       sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
       sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
   sudo apt-get update && sudo apt-get install -y nvidia-container-toolkit
   sudo nvidia-ctk runtime configure --runtime=docker
   sudo systemctl restart docker
   ```

3. **Run setup:**
   ```bash
   cd /mnt/c/Users/yourname/OneDrive/Desktop/openshorts
   chmod +x setup_wsl.sh
   ./setup_wsl.sh
   ```

### Option B: Windows Native (Limited GPU Support)

1. Install Docker Desktop
2. Run `setup_local.bat` as Administrator
3. Edit `.env` with your `GEMINI_API_KEY`

### Option C: Linux/macOS Native

```bash
cd openshorts
chmod +x setup_wsl.sh
./setup_wsl.sh
```

---

## 📁 Importing Kaggle Clips to Local

### Method 1: Manual Import (Simple)
1. Download `top_clips.zip` from Kaggle Output tab
2. Extract to `./output/imported_clips/` on local machine
3. In Dashboard: **Projects** → **Import** → Select folder

### Method 2: Direct Volume Mount (Advanced)
Mount the same `./output` folder in both environments (requires shared storage).

---

## 🎬 Dashboard Features

Once local is running at **http://localhost:5175**:

| Feature | Description |
|---------|-------------|
| **Projects** | View all generated clips, organize by video |
| **Editor** | Trim clips, adjust captions, add hooks, change layout |
| **Captions** | Auto-generated from accurate transcript, editable per-word |
| **Layouts** | TRACK (vertical), SPLIT (side-by-side), SCREENCAST, CAMERA_INSET |
| **Publishing** | One-click post to TikTok, Instagram Reels, YouTube Shorts |
| **Scheduling** | Schedule posts for optimal times |
| **Analytics** | View performance metrics per platform |

---

## ⚙️ Configuration Reference

### Key Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GEMINI_API_KEY` | *required* | Google Gemini API key |
| `WHISPER_MODEL` | `medium` | tiny/small/medium/large-v3 |
| `WHISPER_DEVICE` | `cuda` | cuda/cpu |
| `WHISPER_COMPUTE` | `float16` | float16/float32/int8 |
| `FFMPEG_ENCODER` | `auto` | auto/nvenc/libx264 |
| `MAX_CONCURRENT_JOBS` | `1` | Prevents OOM |
| `JOB_NVENC_SLOTS` | `2` | Concurrent GPU encodes |
| `FFMPEG_THREADS` | `4` | CPU thread limit |
| `EARLY_AUDIO` | `1` | Extract audio early |
| `AUTO_CAPTIONS` | `1` | Burn captions automatically |
| `AUTO_HOOK` | `1` | Add viral hook overlays |
| `CLIP_WORKERS` | `2` | Parallel clip workers |

---

## 🔧 Troubleshooting

### Kaggle Issues

| Problem | Solution |
|---------|----------|
| "No space left on device" | Use chapter-aware pipeline (splits 6hr into 10-20 min segments) |
| "mediapipe solutions not found" | Notebook auto-patches main.py |
| "PyAV metadata_errors" | Notebook auto-patches transcribe_backends.py |
| Download fails (403) | Video may be geo-blocked; try different video |
| "GEMINI_API_KEY not found" | Add secret in Kaggle Secrets (🔒 icon) |

### Local Docker Issues

| Problem | Solution |
|---------|----------|
| "GPU not accessible" | Install nvidia-container-toolkit in WSL (see setup_wsl.sh) |
| OOM (exit -9) | Reduce `MAX_CONCURRENT_JOBS=1`, `FFMPEG_THREADS=4` |
| "CUDA out of memory" | Use `WHISPER_MODEL=small` or `WHISPER_COMPUTE=int8` |
| Port 8000/5175 in use | Change ports in docker-compose.yml |
| Dashboard blank | Check `docker compose logs frontend` |

### Transcription Quality

| Issue | Fix |
|-------|-----|
| Hindi/English mix poor | Use `WHISPER_MODEL=medium` or `large-v3` |
| Missing word timestamps | Ensure `faster-whisper` is used (default) |
| Wrong language detected | Video must have clear speech; music-only falls back to visual |

---

## 📊 Performance Benchmarks

| Video Length | Kaggle T4 (Chapter Mode) | Local RTX 3080 |
|--------------|--------------------------|----------------|
| 10 min | ~2-3 min | ~1-2 min |
| 60 min (6×10min chapters) | ~15-20 min | ~8-12 min |
| 6 hr (20×18min chapters) | ~45-60 min | ~60-90 min |

---

## 🔐 Security Notes

- **Never commit `.env`** (contains API keys)
- **Kaggle Secrets** are encrypted and only accessible in your notebooks
- **Docker volumes** persist data locally only
- **No telemetry** sent without consent

---

## 📚 Additional Resources

- **Architecture docs**: `docs/architecture/`
- **API docs**: http://localhost:8000/docs (when running)
- **GitHub**: https://github.com/chaitanyashimpi/openshorts
- **Issues**: Report bugs on GitHub Issues

---

## 🤝 Support

For issues:
1. Check this guide's troubleshooting section
2. Search existing GitHub Issues
3. Create new Issue with:
   - Environment (Kaggle/Local, GPU model)
   - Error logs
   - Steps to reproduce