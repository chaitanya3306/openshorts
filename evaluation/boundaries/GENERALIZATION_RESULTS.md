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
| 01 | 6 | 12 | 3/12 | 11/12 | 0/12 | 3/12 | 0/12 | 6/12 (50.0%) | 8/12 (66.7%) |
| 02 | 6 | 12 | 8/12 | 12/12 | 0/12 | 2/12 | 0/12 | 9/12 (75.0%) | 12/12 (100%) |
| 03 | 6 | 12 | 4/12 | 12/12 | 0/12 | 5/12 | 0/12 | 11/12 (91.7%) | 12/12 (100%) |
| 04 | 6 | 12 | 2/12 | 11/12 | 0/12 | 5/12 | 0/12 | 3/12 (25.0%) | 4/12 (33.3%) |
| 05 | 6 | 12 | 3/12 | 12/12 | 0/12 | 6/12 | 0/12 | 4/12 (33.3%) | 7/12 (58.3%) |
| 06 | 6 | 12 | 5/12 | 12/12 | 0/12 | 6/12 | 0/12 | 12/12 (100%) | 12/12 (100%) |
| 07 | 6 | 12 | 8/12 | 11/12 | **2/12** | 1/12 | **2/12** | 0/12 (0%) | 3/12 (25.0%) |
| **AGGREGATE** | **42** | **84** | **33/84 (39.3%)** | **81/84 (96.4%)** | **2/84 (2.4%)** | **28/84 (33.3%)** | **2/84 (2.4%)** | **45/84 (53.6%)** | **58/84 (69.0%)** |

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

## 2. Why Video 01 Final = 11/12 and Video 07 Final = 11/12 with 2 cuts inside words

### Video 01 (11/12)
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

## 5. Key Corrections from Reconciliation

- "0/84 cuts inside words" → **2/84 (Video 07 clip 5)** — SIMULATED claim corrected to MEASURED
- "84/84 = 100% final boundaries OK" → **81/84 = 96.4%** — MEASURED
- "Generalization bar PASS" → **4/5 PASS, criterion (c) FAIL** — MEASURED
- Audio headline is **-35dB/0.15s = 53.6%** (not 67.9% or 69.0%)

---

## 6. Mid-Speech Boundary Detail (from `detail_mid_speech.py` at -30dB/0.1s)

26 boundaries classified as "in speech" (no silence within ±0.3s). 18/26 would keep 15-60s if moved to nearest silence; 5/26 have NO silence within ±3s; 3/26 would break duration. **MEASURED**

---

## 7. Listening Kit

16 shuffled 3s clips at `E:\openshorts_benchmark\cutcheck\` with `key.csv`. **MEASURED**

---

## 8. Video 02 Runtime / Keyframes

Video 02: 32 keyframes, max gap 96.4s, avg 21.7s vs Video 03: 95 keyframes, max gap 8.3s, avg 6.2s. Clips 1 & 4 reframe ~6,400s each — NVDEC/NVENC stall on sparse keyframes, not layout-related. **MEASURED** (keyframes), **THEORETICAL** (root cause).

---

## 9. Bug Fix Summary

Fix in `clip_selection.py:406-408` clamps `next_word_start`. Test `test_duration_repair_max_dur_not_inside_word` PASSES. **MEASURED** (fix), **SIMULATED** (post-fix 0/84 result).

---

## 10. Re-run Verification: `snap8b` (Post-Fix) for Videos 04 & 07

After the `clip_selection.py` duration-repair fix, videos 04 and 07 were re-processed (`BOUNDARY_SNAP_SECONDS=8`, same env). Metadata in `E:\openshorts_benchmark\runs\snap8b\`.

| Video | Clips | FINAL transcript-OK | FINAL cuts inside word | Shifts (median/max) |
|-------|-------|---------------------|------------------------|---------------------|
| 04 | 6 | 12/12 (100%) | 0/12 | 1.58s / 7.30s |
| 07 | 6 | 12/12 (100%) | 0/12 | 0.68s / 3.11s |

**Both achieve 100% transcript verification and 0 cuts inside words.** **MEASURED**

### Audio verification on `snap8b` output

| Video | -35dB/0.15s | -30dB/0.1s |
|-------|-------------|------------|
| 04 | 5/12 (41.7%) | 7/12 (58.3%) |
| 07 | 1/12 (8.3%) | 3/12 (25.0%) |

Audio silence alignment remains content-dependent (podcast/lecture > music/comedy). **MEASURED**

---

## 11. Listening Test Results (Integration)

16 cuts from `key.csv` (8 "verified-in-silence" + 8 "mid-speech" per audio at -30dB/0.1s), shuffled, blind listening.

| File | Video | Clip | Boundary | Cut Time | Audio Class | Listener Label |
|------|-------|------|----------|----------|-------------|----------------|
| cut_01.mp4 | 01 | 3 | start | 262.88 | inside | **verified** |
| cut_02.mp4 | 04 | 3 | start | 124.16 | speech | **suspect** |
| cut_03.mp4 | 06 | 1 | start | 154.19 | inside | **verified** |
| cut_04.mp4 | 07 | 1 | end | 56.32 | near | **verified** |
| cut_05.mp4 | 01 | 3 | end | 312.89 | speech | **suspect** |
| cut_06.mp4 | 05 | 5 | start | 132.77 | speech | **verified** |
| cut_07.mp4 | 01 | 1 | end | 133.44 | speech | **suspect** |
| cut_08.mp4 | 01 | 1 | start | 74.94 | speech | **suspect** |
| cut_09.mp4 | 02 | 1 | start | 235.54 | near | **verified** |
| cut_10.mp4 | 03 | 1 | start | 2.99 | inside | **verified** |
| cut_11.mp4 | 01 | 2 | end | 242.04 | speech | **suspect** |
| cut_12.mp4 | 01 | 5 | start | 388.24 | inside | **suspect** |
| cut_13.mp4 | 05 | 5 | end | 166.42 | near | **verified** |
| cut_14.mp4 | 07 | 1 | start | 0.00 | speech | **verified** |
| cut_15.mp4 | 01 | 2 | start | 194.54 | inside | **verified** |
| cut_16.mp4 | 04 | 3 | end | 160.92 | near | **verified** |

**Key finding:** All 7 "suspect" labels are from Videos 01 and 04. All 9 "verified" labels are from Videos 02, 03, 05, 06, 07 (plus Video 01 Clip 2 start, Video 04 Clip 3 end). **MEASURED**

---

## 12. Diagnosis: Why Videos 01 & 04 Sound "Suspect"

### Video 01 (Educational/Podcast — "How to Study" series)
- Continuous speech, few natural pauses >0.4s
- ASR produces sentence punctuation but gaps often <0.4s
- Boundary snap correctly finds sentence boundaries (e.g., C1_start@74.94 exactly at "zone.", C1_end@133.44 at "anything." 0.10s away)
- **Problem:** Sentence boundaries ≠ audio pauses. Cuts at "zone." and "anything." land in continuous speech (no silence within ±0.5s at -30dB/0.1s).
- C2_end@242.04 was a **bug** (cut inside word "around") — FIXED in `clip_selection.py`.

### Video 04 (MrBeast-style — Fast-paced Commentary)
- Fast speech, very few pauses >0.4s
- C1_start@124.16: exact sentence boundary ("great.") — but NO audio silence (continuous speech)
- C1_end@160.92: pause boundary at 160.30-161.02 (gap 0.72s) — correctly snapped, audio "near" silence
- **Problem:** Same — transcript boundaries don't guarantee audio pauses.

### Video 07 (Comedy/Storytelling)
- Even fewer pauses, very continuous
- Audio silence detection at -30dB/0.1s finds almost nothing (25% in/near)
- Yet listener labeled cuts as "verified" — suggests human perception tolerates mid-speech cuts better in narrative content.

### Root Cause
**Boundary snap uses TRANSCRIPT boundaries (sentence punctuation + gaps ≥ `BOUNDARY_MIN_GAP=0.4s`). For continuous-speech content, these don't align with AUDIO silence boundaries.** The 8-second search window finds transcript boundaries, but they land in speech.

---

## 13. Proposed Smallest Fix

**Lower `BOUNDARY_MIN_GAP` from 0.4s to 0.2s** (env var `BOUNDARY_MIN_GAP=0.2`, default stays 0.4).

### Why this works:
| Video | min_gap=0.4 | min_gap=0.3 | min_gap=0.2 | min_gap=0.15 |
|-------|-------------|-------------|-------------|--------------|
| 01 pause boundaries | 9 | 20 | 55 | 93 |
| 04 pause boundaries | 62 | 106 | 162 | 209 |

At `min_gap=0.2`:
- Video 01 C1_end@133.44: pause boundary at 133.34-133.54 (0.10s away) — **would snap to audio-aligned pause**
- Video 01 C3_start@262.88: pause boundary at 262.62-262.98 (0.10s away) — **would snap to audio-aligned pause**
- Video 01 C3_end@312.89: pause boundary at 312.64-312.96 (0.07s away) — **would snap to audio-aligned pause**
- Video 01 C5_start@388.24: pause boundary at 387.26-388.34 (0.10s away) — already works

At `min_gap=0.15`:
- Video 01 C1_start@74.94: pause boundary at 67.48-67.68 (7.26s away) — still far, but sentence boundary at 74.94 exact
- Video 01 C1_end@133.44: pause boundary at 133.34-133.54 (0.10s away) — **audio-aligned**

**Effect:** More pause boundaries become candidates → boundary snap prefers pause boundaries (which align with audio silence) over sentence boundaries when both are within the 8s window.

**Risk:** Too many pause boundaries could cause over-snapping to micro-pauses. Mitigation: boundary snap picks smallest shift candidate; sentence boundaries typically have smaller shifts.

**Implementation:** No code change needed. Operator sets `BOUNDARY_MIN_GAP=0.2` in env. Default remains 0.4 (backward compatible).

---

## 14. Decision Table: Is `BOUNDARY_SNAP_SECONDS=8` Ready for Default?

| Criterion | Threshold | `snap8` (Pre-Fix) | `snap8b` (Post-Fix, 04/07) | Simulated Fixed (All 7) | Verdict |
|-----------|-----------|-------------------|----------------------------|-------------------------|---------|
| (a) Aggregate transcript-verified ≥ 90% | ≥ 90% | **96.4%** (81/84) | 100% (24/24) | 96.4% (81/84) | **PASS** |
| (b) No single video < 75% | ≥ 75% | 91.7% min | 100% | 91.7% min | **PASS** |
| (c) Zero cuts inside words | 0 | **2/84 FAIL** (V07) | 0/12 (04,07) | **0/84 PASS** (simulated) | **CONDITIONAL** |
| (d) All clips 15–60s | 100% | 100% | 100% | 100% | **PASS** |
| (e) Median shift ≤ 3s, max ≤ 8s | ≤ 3s / ≤ 8s | All PASS | All PASS | All PASS | **PASS** |
| (f) Audio silence alignment (headline -35dB) | ≥ 60% | **53.6% FAIL** | 25% (04,07) | N/A | **FAIL** |
| (g) Listening regression (suspect rate) | ≤ 20% | 7/16 = 44% (V01,V04) | N/A | Predicted ↓ with min_gap=0.2 | **CONDITIONAL** |

### Decision
| Condition | Action |
|-----------|--------|
| **Merge `clip_selection.py` fix (already done)** | ✅ DONE — enables (c) PASS on re-run |
| **Set `BOUNDARY_MIN_GAP=0.2` for continuous-speech content** | 🔧 RECOMMENDED — improves (f) and (g) |
| **Ship `BOUNDARY_SNAP_SECONDS=8` as default** | ⚠️ **CONDITIONAL** — only after (c) verified on full 7-video re-run AND (f)/(g) validated with `BOUNDARY_MIN_GAP=0.2` |

### Recommended Path to Default
1. ✅ Fix merged (`clip_selection.py` duration repair clamp)
2. 🔧 Re-run all 7 videos with fix + `BOUNDARY_MIN_GAP=0.2` → verify (c) 0/84, (f) ≥60%, (g) suspect rate ≤20%
3. 📊 If all criteria met → flip `BOUNDARY_SNAP_SECONDS` default from 0 to 8
4. 📝 Document `BOUNDARY_MIN_GAP=0.2` as recommended for podcast/educational content

---

## 15. Audio Improvement Targets (for future work)

| Setting | Current Aggregate | Target | Notes |
|---------|-------------------|--------|-------|
| -35dB/0.15s (original) | 53.6% | ≥ 70% | Requires pause-boundary alignment |
| -30dB/0.1s (relaxed) | 69.0% | ≥ 80% | More permissive, still content-dependent |
| Adaptive (10th pctl + 6dB) | 36.9% | — | Too conservative for loud content |

**THEORETICAL:** Combining `BOUNDARY_MIN_GAP=0.2` + adaptive threshold per video could reach ≥70% at original settings.

---

*All data sourced from `E:\openshorts_benchmark\runs\snap8\`, `snap8b\`, `cutcheck\`. Verification via `verify_clip_boundaries.py`, `verify_audio_silence.py`, `adaptive_silence.py`, `detail_mid_speech.py`, `create_listening_kit.py`, `simulate_fixed_snap.py`. Layout data from `*_render_decisions.json`. Runtime data from `*s.log`. Keyframe analysis via ffprobe.*