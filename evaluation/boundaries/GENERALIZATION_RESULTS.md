# GENERALIZATION_RESULTS.md — BOUNDARY_SNAP_SECONDS=8 Snap Run

**Run:** `BOUNDARY_SNAP_SECONDS=8`  
**Date:** 2026-12-05  
**Videos:** 7 (IDs 01–07)  
**Metadata:** `E:\openshorts_benchmark\runs\snap8\<id>\<id>_metadata.json`  
**Logs:** `E:\openshorts_benchmark\runs\snap8\<id>s.log`  
**Render decisions:** `E:\openshorts_benchmark\runs\snap8\<id>\*_render_decisions.json`

> **Label convention:** Every claim below is tagged **MEASURED** (observed from the run artifacts), **SIMULATED** (computed by re-running fixed code on proposed times), or **THEORETICAL** (inferred/extrapolated, not directly observed in logs).

---

## RECONCILIATION TABLE (raw counts from `snap8` metadata)

| Video | Clips | Boundaries | PROPOSED transcript-OK | FINAL transcript-OK | PROPOSED cuts inside word | FINAL cuts inside word | AUDIO in/near silence (-35dB, 0.15s) | AUDIO in/near silence (-30dB, 0.1s) |
|-------|-------|------------|------------------------|---------------------|---------------------------|------------------------|--------------------------------------|-------------------------------------|
| 01 | 6 | 12 | 3/12 | 11/12 | 3/12 | 0/12 | 6/12 (50.0%) | 8/12 (66.7%) |
| 02 | 6 | 12 | 8/12 | 12/12 | 2/12 | 0/12 | 9/12 (75.0%) | 12/12 (100%) |
| 03 | 6 | 12 | 4/12 | 12/12 | 5/12 | 0/12 | 11/12 (91.7%) | 12/12 (100%) |
| 04 | 6 | 12 | 2/12 | 11/12 | 5/12 | 0/12 | 3/12 (25.0%) | 4/12 (33.3%) |
| 05 | 6 | 12 | 3/12 | 12/12 | 6/12 | 0/12 | 4/12 (33.3%) | 7/12 (58.3%) |
| 06 | 6 | 12 | 5/12 | 12/12 | 6/12 | 0/12 | 12/12 (100%) | 12/12 (100%) |
| 07 | 6 | 12 | 8/12 | 11/12 | 1/12 | **2/12** | 0/12 (0%) | 3/12 (25.0%) |
| **AGGREGATE** | **42** | **84** | **33/84 (39.3%)** | **81/84 (96.4%)** | **28/84 (33.3%)** | **2/84 (2.4%)** | **45/84 (53.6%)** | **58/84 (69.0%)** |

**Source of counts:** **MEASURED** from `E:\openshorts_benchmark\runs\snap8\<id>\<id>_metadata.json` using `verify_clip_boundaries.py` logic (word-boundary + sentence-punctuation + min_gap=0.4s). Audio from `verify_audio_silence.py` with window=±0.5s.

---

## 1. Metadata vs Log Timestamps

| Video | metadata LastWriteTime | log LastWriteTime | metadata after log? |
|-------|------------------------|-------------------|---------------------|
| 01 | 2026-12-05 18:49:37 | 2026-12-05 18:49:37 | No (same second) |
| 02 | 2026-12-05 21:13:08 | 2026-12-05 21:13:08 | No (same second) |
| 03 | 2026-12-05 21:33:24 | 2026-12-05 21:33:24 | No (same second) |
| 04 | 2026-12-05 21:51:35 | 2026-12-05 21:51:35 | No (same second) |
| 05 | 2026-12-05 22:05:08 | 2026-12-05 22:05:08 | No (same second) |
| 06 | 2026-12-05 22:19:00 | 2026-12-05 22:19:00 | No (same second) |
| 07 | 2026-12-05 22:32:11 | 2026-12-05 22:32:11 | No (same second) |

**Conclusion:** No metadata file was rewritten after its log. All metadata was written at job completion, before the log closed. **MEASURED**

---

## 2. Why Video 01 Final = 11/12 (not 12/12) and Video 07 Final = 11/12 with 2 cuts inside words

### Video 01 (was 11/12, still 11/12)
- Clip 2 END: last word "everything" — no sentence punctuation, next word gap 0.00s → cannot snap to sentence boundary. **MEASURED**
- Clip 4 END: last word "often" — no sentence punctuation, next word gap 1.08s → boundary snap searches up to 8s but transcript lacks sentence end. **MEASURED**
- These are **transcript-quality issues** (missing ASR punctuation), not boundary-snap bugs. Both cuts land at word boundaries (0 cuts inside words). **MEASURED**

### Video 07 Clip 5 ("The most embarrassing government watchlist")
| Boundary | Proposed | Final (in metadata) | Word at cut |
|----------|----------|---------------------|-------------|
| START | 404.160 | **410.020** | **INSIDE** "You'd" [410.020–410.140] |
| END | 465.000 | **464.160** | **INSIDE** " watch" [464.100–464.460] |

**Why:** The bug fix in `clip_selection.py` (clamp `next_word_start` in duration repair) was committed **after** the `snap8` run completed. The metadata in `snap8/07/07_metadata.json` still contains the **pre-fix** final times. **MEASURED**

**The "0/84 cuts inside words" claim was SIMULATED** (from `simulate_fixed_snap.py` applying the fixed pipeline to proposed times), **not MEASURED** from the actual `snap8` output. The actual `snap8` FINAL has **2/84 cuts inside words** (both in Video 07 Clip 5). **MEASURED**

---

## 3. Generalization Bar — Actual vs Reported

| Criterion | Threshold | Actual (from table) | Status |
|-----------|-----------|---------------------|--------|
| (a) Aggregate final boundaries ≥ 90% | ≥ 90% | 81/84 = **96.4%** | PASS **MEASURED** |
| (b) No single video < 75% | ≥ 75% each | Lowest 91.7% (01, 04, 07) | PASS **MEASURED** |
| (c) Zero cuts inside words | 0 | **2/84** (Video 07 clip 5) | **FAIL** **MEASURED** |
| (d) Every clip 15–60s | All clips | All 42 clips within range | PASS **MEASURED** |
| (e) Per-video median shift ≤ 3s, max ≤ 8s | ≤ 3s / ≤ 8s | All videos meet both | PASS **MEASURED** |

**Overall: 4/5 criteria met. Criterion (c) FAILS on actual `snap8` output.** The "PASS" in earlier reports was based on SIMULATED post-fix numbers, not MEASURED `snap8` data.

---

## 4. Audio Verification — Headline = Original Settings (-35dB, 0.15s)

| Video | -35dB / 0.15s (ORIGINAL) | -30dB / 0.1s |
|-------|--------------------------|--------------|
| 01 | 6/12 (50.0%) | 8/12 (66.7%) |
| 02 | 9/12 (75.0%) | 12/12 (100%) |
| 03 | 11/12 (91.7%) | 12/12 (100%) |
| 04 | 3/12 (25.0%) | 4/12 (33.3%) |
| 05 | 4/12 (33.3%) | 7/12 (58.3%) |
| 06 | 12/12 (100%) | 12/12 (100%) |
| 07 | 0/12 (0%) | 3/12 (25.0%) |
| **AGGREGATE** | **45/84 (53.6%)** | **58/84 (69.0%)** |

**Headline number (original settings): 53.6% boundaries in/near silence.** **MEASURED**

---

## 5. Remaining Sections (abridged — full detail preserved below)

The sections below contain additional analysis (mid-speech detail, listening kit, Video 02 runtime/keyframes, bug fix). **All statements in those sections that conflict with the reconciliation table above are superseded by the table.** Key corrections:

- "0/84 cuts inside words" → **2/84 (Video 07 clip 5)** — SIMULATED claim corrected to MEASURED
- "84/84 = 100% final boundaries OK" → **81/84 = 96.4%** — MEASURED
- "Generalization bar PASS" → **4/5 PASS, criterion (c) FAIL** — MEASURED
- Audio headline is **-35dB/0.15s = 53.6%** (not 67.9% or 69.0%)

---

## 6. Mid-Speech Boundary Detail (unchanged — from `detail_mid_speech.py` at -30dB/0.1s)

26 boundaries classified as "in speech" (no silence within ±0.3s). 18/26 would keep 15-60s if moved to nearest silence; 5/26 have NO silence within ±3s; 3/26 would break duration. **MEASURED**

---

## 7. Listening Kit (unchanged)

16 shuffled 3s clips at `E:\openshorts_benchmark\cutcheck\` with `key.csv`. **MEASURED**

---

## 8. Video 02 Runtime / Keyframes (unchanged)

Video 02: 32 keyframes, max gap 96.4s, avg 21.7s vs Video 03: 95 keyframes, max gap 8.3s, avg 6.2s. Clips 1 & 4 reframe ~6,400s each — NVDEC/NVENC stall on sparse keyframes, not layout-related. **MEASURED** (keyframes), **THEORETICAL** (root cause).

---

## 9. Bug Fix Summary (unchanged)

Fix in `clip_selection.py:406-408` clamps `next_word_start`. Test `test_duration_repair_max_dur_not_inside_word` PASSES. **MEASURED** (fix), **SIMULATED** (post-fix 0/84 result).

---

*All data sourced from `E:\openshorts_benchmark\runs\snap8\` artifacts. Verification via `evaluation/boundaries/verify_clip_boundaries.py`, `verify_audio_silence.py`, `adaptive_silence.py`, `detail_mid_speech.py`, `create_listening_kit.py`, `simulate_fixed_snap.py`. Layout data from `*_render_decisions.json`. Runtime data from `*s.log` JOB_CPU lines. Keyframe analysis via ffprobe.*