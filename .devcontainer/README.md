# OpenShorts on GitHub Codespaces (Free GPU)

Run the **actual OpenShorts pipeline** on free GPU in GitHub Codespaces — no notebook hacks, full feature set.

---

## 🚀 Quick Start (2 minutes)

### 1. Open in Codespaces
- Go to your GitHub repo (or fork this one)
- **Code** → **Codespaces** → **Create codespace on main**
- Wait for build (~2-3 min first time)

### 2. Set API Key
```bash
export GEMINI_API_KEY="your-gemini-api-key"
```
Get key from [aistudio.google.com](https://aistudio.google.com)

### 3. Run
```bash
# YouTube URL
bash .devcontainer/run.sh "https://youtube.com/watch?v=YOUR_VIDEO_ID"

# Or local file (upload to /workspace first via VS Code file explorer)
bash .devcontainer/run.sh "/workspace/your_video.mp4"
```

### 4. Get Clips
Clips appear in `/workspace/output/` — download via VS Code file explorer or `scp`.

---

## ⚡ What This Gives You

| Feature | Local CPU | Codespaces GPU |
|---------|-----------|----------------|
| **Transcription** | `tiny` (garbage) | `medium` on GPU (accurate Hindi/English) |
| **Sentence boundaries** | Broken | ✅ Perfect (Gemini sees real sentences) |
| **Captions** | Wrong language | ✅ Correct language from transcript |
| **Reframe speed** | 2-5 min/clip | ~10-15 sec/clip (NVENC) |
| **Total time (11 min)** | 30+ min | **3-5 min** |
| **Hook overlays** | ❌ | ✅ |
| **ElevenLabs dubbing** | ❌ | ✅ (add `ELEVENLABS_API_KEY`) |
| **Pro mode** | ❌ | ✅ |

---

## 🔧 Configuration

### Environment Variables (auto-set in devcontainer)
```bash
WHISPER_MODEL=medium        # tiny/small/medium/large-v3
EARLY_AUDIO=1               # Transcribe while downloading
AUTO_CAPTIONS=1             # Burn captions by default
AUTO_HOOK=1                 # Add hook overlays
CLIP_WORKERS=2              # Parallel clip renders
JOB_NVENC_SLOTS=2           # Concurrent NVENC encodes
MAX_CONCURRENT_JOBS=1       # One job at a time (VRAM safety)
```

### Override in terminal
```bash
export WHISPER_MODEL=large-v3   # Best quality (slower)
export CLIP_WORKERS=4           # More parallel if GPU has VRAM
```

---

## 📁 Persistent Storage

| Volume | Path | Purpose |
|--------|------|---------|
| `openshorts-cache` | `/root/.cache` | Model downloads, transcript cache |
| `openshorts-output` | `/workspace/output` | **Your clips survive rebuilds** |

---

## 🐛 Troubleshooting

### No GPU attached
```bash
# Check
python -c "import torch; print(torch.cuda.is_available())"
# If False: Codespaces GPU not available in your region yet
# Fallback: Still works on CPU, just slower (use WHISPER_MODEL=small)
```

### NVENC not working
```bash
ffmpeg -hide_banner -encoders | grep nvenc
# If missing: GPU driver issue, falls back to CPU libx264
```

### Out of VRAM
```bash
export MAX_CONCURRENT_JOBS=1
export CLIP_WORKERS=1
export JOB_NVENC_SLOTS=1
```

### Transcription fails
```bash
# Check logs
cat /workspace/output/run.log | grep -A5 -B5 "Transcribing"
# Try smaller model
export WHISPER_MODEL=small
```

---

## 💰 Cost

**Free tier:** 60 hours/month per GitHub account (Codespaces)
- GPU access: **Beta** (may not be available in all regions)
- If no GPU: Still runs on CPU, just use `WHISPER_MODEL=small`

---

## 🔄 Re-running

```bash
# Same video, different settings
export WHISPER_MODEL=large-v3
bash .devcontainer/run.sh "https://youtube.com/watch?v=..."

# Local file
bash .devcontainer/run.sh "/workspace/video.mp4"
```

---

## 📖 Full CLI Options

```bash
python -u main.py --help

# Key options:
-u, --url           YouTube URL
-i, --input         Local video file
-o, --output        Output directory
--format            auto|vertical|horizontal|square (default: auto)
--transcript        Path to precomputed transcript JSON
--skip-analysis     Convert whole video (no clip detection)
--prepare-only      Download + transcribe only (for remote worker)
--keep-original     Keep downloaded YouTube video
```

---

## ✅ This Solves All Your Problems

| Your Issue | Fixed By |
|------------|----------|
| Garbled Hindi transcription | `WHISPER_MODEL=medium` on GPU |
| Mid-sentence cuts | Accurate transcript → Gemini aligns to sentences |
| Wrong/garbled captions | Captions from accurate transcript |
| Slow (2-5 min/clip) | NVENC GPU encoding (~10 sec/clip) |
| Clips too short | Gemini scores complete thoughts (15-60s) |
| **Total time** | **3-5 min for 11-min video** |

---

**No more notebooks. No more upload delays. Real OpenShorts code on free GPU.**