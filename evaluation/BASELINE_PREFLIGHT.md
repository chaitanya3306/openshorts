# Baseline Pre-flight Audit

Branch: `eval/persist-decisions`  
Date: 2025-12-03  
Mode: **READ-ONLY** — no pipeline runs, no code changes, no new files except this report.

---

## 0. fcntl Stub

**Status**: **No fcntl stub exists in the repo.** The codebase imports `fcntl` directly (Unix-only) in multiple modules:

- `yt_account.py` (line 40)
- `remote_worker.py` (line 25)
- `gpu_render.py`
- `pro_mode.py`
- `source_cache.py`
- `cloud/alerts.py`
- `cloud/geoip.py`
- `cloud/queue_watch.py`

On Windows, any test importing these modules fails with `ModuleNotFoundError: No module named 'fcntl'`. The test suite handles this via `pytest.importorskip("fcntl")` in individual test files (e.g., `test_pro_mode.py`, `test_reframe_v2.py`). **Not tracked in git** — no stub file was committed.

---

## 1. Headless CLI Entry Point

**Command**:
```bash
python main.py -i <local_video_path> -o <output_dir> [options]
```

**Exact arguments**:
| Flag | Required | Description |
|------|----------|-------------|
| `-i, --input` | Yes* | Path to local video file |
| `-u, --url` | Yes* | YouTube URL (mutually exclusive with `-i`) |
| `-o, --output` | No | Output directory (multi-clip) or file (`--skip-analysis`) |
| `--keep-original` | No | Keep downloaded YouTube video |
| `--skip-analysis` | No | Skip AI clip selection; convert whole video |
| `--format` | No | `auto` (9:16), `horizontal` (16:9), `square` (1:1) |
| `--transcript` | No | Path to precomputed transcript JSON (skips transcription) |
| `--prepare-only` | No | Fetch & cut source, print `SOURCE_READY <path>`, exit (for remote worker) |

**Pipeline stages executed** (for `-i local.mp4 -o out/`):
1. **Scene detection** (TransNetV2 via `scene_detection.py`)
2. **Layout picker** (if `AUTO_LAYOUT=1`, sends 12 frames to Gemini)
3. **Transcription** (Parakeet → faster-whisper fallback; `TRANSCRIBE_BACKEND`)
4. **Clip selection** (Gemini on transcript, or `get_visual_clips` for silent video)
5. **Reframe/render** (`reframe_v2.render` per clip — NVENC or CPU)
6. **Captions** (burned SRT/ASS via `subtitles.py`)
7. **Hook overlay** (via `hooks.py`)
8. **Metadata** written to `<output_dir>/<video_title>_metadata.json`

**Output clips**: `<output_dir>/<video_title>_clip_1.mp4`, `_clip_2.mp4`, …  
**Canonical files are clean**; free-plan watermark is only on served `wm_` copy (`main.mark_delivery`).

---

## 2. Config Audit — Environment Variables

| Env Var | Current Value | Source | Fallback / Behaviour if Unset |
|---------|---------------|--------|------------------------------|
| **GEMINI_API_KEY** | **SET** | `.env` | Required for layout picker, `get_visual_clips`, screencast detection. Without it: layout picker returns "none", `get_visual_clips` fails job, screencast falls back to GENERAL. |
| **LLM_BASE_URL** | UNSET | — | When unset, `llm_backend.provider() == "gemini"`. Moment picker uses Gemini. Set to enable Ollama/vLLM/OpenRouter compatible endpoint. |
| **AUTO_LAYOUT** | `0` (off) | `.env` default | Off: layout picker never runs; scenes use face-count heuristic (TRACK vs GENERAL). On (`=1`): runs once per video, sends 12 frames to Gemini, enables `screencast_layout`, `split_layout`, `active_speaker` per decision. Shadow mode (`=shadow`): decides, logs, applies nothing. |
| **TRANSCRIBE_BACKEND** | `whisper` | `.env` default | Default: `whisper` (faster-whisper). `parakeet`: tries NVIDIA Parakeet (onnx-asr) first, falls back to whisper on error/unsupported language. |
| **WHISPER_MODEL** | `medium` | `.env` | Used by `subtitles.get_whisper_config()` for caption generation. Faster-whisper model size: `tiny`, `small`, `medium`, `large-v3`. |
| **WHISPER_DEVICE** | `cuda` | `.env` | `cuda` or `cpu`. Faster-whisper device. GPU whisper falls back to CPU on CUDA OOM. |
| **FFMPEG_ENCODER** | `auto` | `.env` | `auto`: detect NVENC, else `libx264`. `nvenc`: force NVENC (errors if unavailable). `libx264`: CPU. |
| **SPLIT_LAYOUT** | `0` (off) | default | Off: no SPLIT upgrade on GENERAL scenes. On (`=1`): enables 2-person stacked layout on qualifying GENERAL scenes (coexistence ≥0.5, separation ≥0.20). |
| **PANEL_LAYOUT** | `0` (off) | default | Off: no PANEL upgrade. On (`=1`): enables 3-4 person 2×2 grid on qualifying GENERAL scenes. |
| **MIN_SPEECH_WORDS** | `8` | default | Minimum total words for transcript to drive clip selection. Below → switches to visual analysis (`get_visual_clips`). |
| **MIN_SPEECH_WORDS_PER_MIN** | `5` | default | Minimum words/minute density. Below → switches to visual analysis. |
| **CLIP_MIN_SECONDS** | `15.0` | default | Minimum clip duration (clamped 5–175). |
| **CLIP_MAX_SECONDS** | `60.0` | default | Maximum clip duration (clamped 10–180). |
| **CLIP_TARGET_MIN / CLIP_TARGET_MAX** | unset | default | Override min/max clips per job (API sets these). |
| **VISION_SEGMENT_SECONDS** | `2400` | default | Max seconds per vision segment for silent videos. |
| **VISION_MAX_SEGMENTS** | `8` | default | Max segments for silent video analysis. |
| **ASR_HOST_SLOTS** | `2` | default | Host-wide GPU transcription slots (cross-process lock). |
| **ASR_GPU_CONCURRENCY** | `1` | default | In-process GPU transcription semaphore. |
| **JOB_NVENC_SLOTS** | `2` | `.env` | Concurrent NVENC encodes per host. |
| **MAX_CONCURRENT_JOBS** | `1` | `.env` | Job queue concurrency (sized by VRAM). |
| **EARLY_AUDIO** | `1` | `.env` | Start transcription while video downloads (YouTube only). |
| **AUTO_CAPTIONS** | `1` | `.env` | Burn subtitles on output clips. |
| **AUTO_HOOK** | `1` | `.env` | Add hook overlay to clips. |
| **LAYOUT_SAMPLE_FRAMES** | `12` | default | Frames sent to layout picker. |
| **LAYOUT_SAMPLE_WIDTH** | `1024` | default | Frame width for layout picker. |
| **SPLIT_TIGHTNESS** | `0.8` | default | Crop tightness for SPLIT (0.8 = 1.11× upscale on 1080p). |
| **PANEL_TIGHTNESS** | `0.85` | default | Crop tightness for PANEL. |

---

## 3. Why 03_podcast_2p_sidebyside Rendered All GENERAL

**MEASURED** from code and logs:

1. **Layout picker did NOT run**: `AUTO_LAYOUT=0` (default, unset in `.env`). The `layout_picker.ENABLED` is `False`, so `pick_and_apply()` is never called (see `main.py:2985-3000`).

2. **Scene strategy heuristic** (`main.analyze_scenes_strategy`) ran:
   - Samples 5 frames per scene, detects faces via MediaPipe/YOLO.
   - Decision: `avg_faces > 1.2 or avg_faces < 0.5 → GENERAL`, else `TRACK`.
   - This 2-person side-by-side podcast yields ~2 faces/frame → `avg_faces ≈ 2.0` → **all scenes classified GENERAL**.

3. **SPLIT_LAYOUT=0** (default off): The SPLIT upgrade (which would stack 2 speakers on GENERAL scenes) is **disabled**. Code path in `reframe_v2.py:718-724` skips `split_layout.detect_split_scenes()` when `passthrough` or when `SPLIT_LAYOUT` env is off (checked inside `detect_split_scenes`).

4. **PANEL_LAYOUT=0** (default off): PANEL only handles 3-4 people, irrelevant here.

5. **Gemini API key IS present** (`GEMINI_API_KEY=SET`), but unused for layout because `AUTO_LAYOUT=0`. The clip selection (`get_viral_clips`) uses Gemini on the transcript — that worked (clips were found).

**Result**: Every scene → GENERAL → `general_filtergraph` (blurred background, content scaled to height ratio). No SPLIT, no PANEL, no TRACK.

**To get SPLIT**: Set `SPLIT_LAYOUT=1` (and ideally `AUTO_LAYOUT=1` so the video-level decision enables per-scene modules).

---

## 4. Windows vs Docker

**Windows native (Python 3.13 + fcntl stub) is NOT a supported path for baseline runs.**

| Aspect | Windows Native | Docker (docker compose) |
|--------|----------------|-------------------------|
| `fcntl` | Missing — tests skip, modules fail at import | Present (Linux) |
| NVENC | Works if NVIDIA driver + CUDA toolkit installed | Works with `deploy.resources.reservations.devices: nvidia` |
| CUDA/GPU | Manual driver/toolkit management | Containerized via NVIDIA Container Toolkit |
| Transcription (Parakeet/whisper) | `onnxruntime-gpu` + CUDA DLLs fragile | Pre-baked in image |
| `yt-dlp` cookies | File paths differ | Mount `/app/cookies.txt` |
| Reproducibility | Low (host deps vary) | High (fixed image) |

**Recommended baseline command**:
```bash
# 1. Ensure .env has GEMINI_API_KEY, and optionally:
#    SPLIT_LAYOUT=1 PANEL_LAYOUT=1 AUTO_LAYOUT=1
docker compose build

# 2. Run single job headless inside container:
docker compose run --rm backend \
  python main.py -i /app/input/video.mp4 -o /app/output
```

**Required for Docker baseline**:
- `.env` with `GEMINI_API_KEY` (mounted via `docker compose` env or `-e`)
- NVIDIA GPU + `nvidia-container-toolkit` on host
- Input video placed in `./input/` (bind-mounted to `/app/input`)
- Output written to `./output/` (bind-mounted to `/app/output`)

---

## 5. Empty Transcript in Earlier Baseline

**Root cause** (from code): `speech_is_sparse()` returns `True` when transcript has < `MIN_SPEECH_WORDS` (default 8) total words **OR** < `MIN_SPEECH_WORDS_PER_MIN` (default 5) words/minute.

In `main.py:3099-3105`:
```python
if transcript is not None and speech_is_sparse(transcript, duration):
    n_words = sum(len((sg.get("text") or "").split()) for sg in transcript["segments"])
    print(f"🔇 Only {n_words} word(s) of speech in {duration:.0f}s — switching to visual analysis.")
    transcript = None
```

When `transcript = None`, the pipeline calls `get_visual_clips()` (Gemini on video frames) instead of `get_viral_clips()` (Gemini on transcript). If `GEMINI_API_KEY` is missing or vision fails, the job raises `RuntimeError: "Clip detection failed"`.

**For transcription to work in baseline**:
1. Audio must be present and decodable (ffmpeg/avprobe reads it).
2. `TRANSCRIBE_BACKEND=whisper` (default) with `WHISPER_MODEL` and `WHISPER_DEVICE` set.
3. Video must have ≥8 words total **AND** ≥5 words/minute density.
4. No CUDA OOM (GPU whisper falls back to CPU; Parakeet falls back to whisper).
5. Language must be in faster-whisper support (Parakeet only supports 25 European langs).

**Fix for baseline**: Ensure test videos have speech, or lower thresholds via env:
```bash
MIN_SPEECH_WORDS=1 MIN_SPEECH_WORDS_PER_MIN=0.1
```
(But this will produce poor clip selections on truly silent footage.)

---

## Summary for Baseline Run

| Requirement | Status |
|-------------|--------|
| `GEMINI_API_KEY` | ✅ SET |
| `SPLIT_LAYOUT=1` | ❌ UNSET (needs to be set for 2-person podcast) |
| `PANEL_LAYOUT=1` | ❌ UNSET (needs for 3-4 person) |
| `AUTO_LAYOUT=1` | ❌ UNSET (needs for layout picker) |
| Run in Docker | ⚠️ RECOMMENDED (Windows fcntl/CUDA issues) |
| Transcription thresholds | ⚠️ Defaults may reject sparse speech |

**Minimal env for meaningful baseline on podcast content**:
```bash
GEMINI_API_KEY=<key>
SPLIT_LAYOUT=1
AUTO_LAYOUT=1
TRANSCRIBE_BACKEND=whisper
WHISPER_MODEL=medium
WHISPER_DEVICE=cuda
FFMPEG_ENCODER=auto
```

Run via `docker compose run --rm backend python main.py -i /app/input/03_podcast_2p_sidebyside.webm -o /app/output`