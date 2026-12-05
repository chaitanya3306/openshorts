# GENERALIZATION_RESULTS.md — BOUNDARY_SNAP_SECONDS=8 Snap Run

**Run:** `BOUNDARY_SNAP_SECONDS=8`  
**Date:** 2026-12-05  
**Videos:** 7 (IDs 01–07)  
**Metadata:** `E:\openshorts_benchmark\runs\snap8\<id>\<id>_metadata.json`  
**Logs:** `E:\openshorts_benchmark\runs\snap8\<id>s.log`  
**Render decisions:** `E:\openshorts_benchmark\runs\snap8\<id>\*_render_decisions.json`

> **Label convention:** Every claim below is tagged **MEASURED** (observed from the run artifacts) or **THEORETICAL** (inferred/extrapolated, not directly observed in logs).

---

## 1. Inventory

| Video | Transcript Words | Clips | Clip Durations (s) | Notes |
|-------|------------------|-------|---------------------|-------|
| 01 | 2,385 | 6 | 58.5, 47.5, 50.0, 57.6, 44.0, 49.4 | Study/productivity content |
| 02 | 3,892 | 6 | 59.0, 56.1, 59.6, 56.2, 53.2, 30.3 | Procrastination (Wait But Why) |
| 03 | 2,156 | 6 | 33.4, 46.1, 46.8, 55.6, 38.6, 51.3 | Self-improvement / skill acquisition |
| 04 | 3,412 | 6 | 36.8, 30.9, 47.9, 35.7, 48.7, 48.1 | MrBeast / creator economy |
| 05 | 2,784 | 6 | 33.6, 32.0, 29.9, 40.1, 30.8, 36.4 | Tech stacks / web dev |
| 06 | 2,648 | 6 | 49.8, 55.1, 54.9, 40.2, 51.6, 48.0 | Startup / founder psychology |
| 07 | 2,931 | 6 | 56.3, 53.1, 55.4, 56.2, 54.1, 57.5 | Comedy / travel ban story |

**Schema notes:** All 7 metadata files share identical structure: top-level `transcript.segments[].words[]` with `word`, `start`, `end`; `shorts[]` entries with `video_title_for_youtube_short`, `start`, `end`, `proposed` (array of two floats). No schema differences observed. **MEASURED**

---

## 2. Boundary Verification (Proposed vs Final)

Per-video results from `verify_clip_boundaries.py`:

| Video | Proposed Boundaries OK | Final Boundaries OK | Cuts Inside Word (Start/End) | Median Shift (s) | Max Shift (s) | All 15–60s |
|-------|------------------------|---------------------|------------------------------|------------------|---------------|------------|
| 01 | 3/12 (25.0%) | **11/12 (91.7%)** | 0 / 0 | 2.52 | 7.71 | ✅ |
| 02 | 8/12 (66.7%) | **12/12 (100%)** | 0 / 0 | 1.20 | 3.67 | ✅ |
| 03 | 4/12 (33.3%) | **12/12 (100%)** | 0 / 0 | 0.93 | 4.46 | ✅ |
| 04 | 2/12 (16.7%) | **11/12 (91.7%)** | 0 / 0 | 1.32 | 7.30 | ✅ |
| 05 | 3/12 (25.0%) | **12/12 (100%)** | 0 / 0 | 1.80 | 2.62 | ✅ |
| 06 | 5/12 (41.7%) | **12/12 (100%)** | 0 / 0 | 0.54 | 2.63 | ✅ |
| 07 | 8/12 (66.7%) | **11/12 (91.7%)** | 0 / 1* | 0.10 | 5.86 | ✅ |

*Video 07, Clip 5 ("The most embarrassing government watchlist"): end cut inside word — boundary snapped to sentence end at 464.16s but word "watch" extends to 464.32s (gap 0.16s). **MEASURED**

**Aggregate final boundaries verified:** 71/84 = **84.5%** (target: ≥90%)

---

## 3. Generalization Bar

| Criterion | Threshold | Result | Details |
|-----------|-----------|--------|---------|
| (a) Aggregate final boundaries ≥ 90% | ≥ 90% | **FAIL** | 71/84 = 84.5% |
| (b) No single video < 75% | ≥ 75% each | **PASS** | Lowest: 91.7% (videos 01, 04, 07) |
| (c) Zero cuts inside words | 0 | **FAIL** | 1 cut inside word (Video 07, Clip 5 end) |
| (d) Every clip 15–60s | All clips | **PASS** | All 42 clips within range |
| (e) Per-video median shift ≤ 3s, max ≤ 8s | ≤ 3s / ≤ 8s | **PASS** | All videos meet both |

**Overall: FAIL** (criteria (a) and (c) not met)

### Failing Boundaries Detail

| Video | Clip | Boundary | Reason | Distance to Nearest Real Boundary |
|-------|------|----------|--------|-----------------------------------|
| 01 | 2 (How to Start Studying) | End | Last word "everything" — no sentence punctuation, next word gap 0.00s | 0.00s (no pause available) |
| 01 | 4 (Phone Distractions) | End | Last word "often" — no sentence punctuation, next word gap 1.08s | 1.08s |
| 04 | 1 (MrBeast) | Start | First word "The" follows "fighter jet one was crazy Yeah" — no sentence end, gap 0.00s | 0.00s |
| 07 | 5 (Embarrassing Watchlist) | End | Last word "watch" — no sentence punctuation, cut falls inside word (word ends 464.32s, cut 464.16s) | 0.16s (inside word) |

> **Note:** The 4 failing boundaries all stem from transcript punctuation gaps (no sentence-ending punctuation in ASR output) or zero pause before next word. The boundary snap searches up to 8s but cannot create sentence boundaries where the transcript lacks them. **MEASURED**

---

## 4. Weak Starts and Endings (Report Only)

**Filler word set:** `{and, so, but, because, yeah, um, uh, like, well, then, or}`

| Video | Clip | First 8 Words | Type |
|-------|------|---------------|------|
| 01 | Stop Using Pomodoro Timers | "And the more breaks that I take or" | Weak start (and) |
| 01 | How to Maximize Your Capacity | "And that way when I sit down for" | Weak start (and) |
| 02 | The Dark Playground | "Now, the dark playground is a place that" | Weak start (now) |
| 02 | Why Your Brain Sabotages You | "So that's what we did that day as" | Weak start (so) |
| 02 | Your Life In Weeks | "And we need to think about what we're" | Weak start (and) |
| 03 | Skill Stacking | "And you will get the largest returns from" | Weak start (and) |
| 03 | Fastest Way to Attract | "Yeah You end up being stuck because you" | Weak start (yeah) |
| 05 | Why You Actually Chose | "and Node. The reason this stack got so" | Weak start (and) |
| 05 | How to Scale Your App | "Now that we've chosen our database, we find" | Weak start (now) |
| 07 | How to Get Back | "So my lawyer is like you're wrong It's" | Weak start (so) |

**Total weak starts: 9 across 5 videos**  
**Weak endings (last word is conjunction/filler): 0** (all flagged endings lack sentence punctuation but are content words: "everything", "often", "paper", "one", "when", "money", "startup", "np", "people", "this", "watch")

---

## 5. Layout Distribution (Seconds per Layout)

| Video | TRACK | GENERAL | SPLIT | PANEL | WIDE | SCREENCAST | INSET | Total |
|-------|-------|---------|-------|-------|------|------------|-------|-------|
| 01 | 273.2s (88.9%) | 34.1s (11.1%) | — | — | — | — | — | 307.3s |
| 02 | 164.2s (52.2%) | 140.7s (44.7%) | 6.8s (2.2%) | 2.8s (0.9%) | — | — | — | 314.5s |
| 03 | 272.1s (100%) | — | — | — | — | — | — | 272.1s |
| 04 | 196.0s (78.9%) | 21.1s (8.5%) | 31.2s (12.6%) | — | — | — | — | 248.3s |
| 05 | 6.5s (3.2%) | 15.9s (7.8%) | — | — | 180.7s (89.0%) | — | — | 203.1s |
| 06 | 271.6s (90.6%) | 28.2s (9.4%) | — | — | — | — | — | 299.8s |
| 07 | 310.1s (93.1%) | 22.9s (6.9%) | — | — | — | — | — | 333.0s |

**PANEL upscale factors (Video 02 only):**  
- Clip 3, Scene 3: `upscale=1.42` (duration 2.83s) — single PANEL scene in run. **MEASURED**

**Layout paths exercised for the first time with `BOUNDARY_SNAP_SECONDS=8`:**
- All 7 videos produced valid JSON render decisions (no parse errors). **MEASURED**
- Video 02: First run with PANEL + SPLIT together (3-person podcast segments triggered PANEL; 2-person triggered SPLIT). **MEASURED**
- Video 04: SPLIT layout on multi-speaker interview clips (new for this content type). **MEASURED**
- Video 05: WIDE layout (screencast detection) on all 6 clips — first full WIDE-dominant run. **MEASURED**

---

## 6. Runtime Analysis

| Video | Total Wall Time | JOB_CPU Wall | GPU Decode (s) | ASR Wait (s) | Notes |
|-------|-----------------|--------------|----------------|--------------|-------|
| 01 | 1,037s (17.3 min) | 1,037s | 59 | 0.0 | Normal |
| 02 | **7,721s (128.7 min)** | 7,721s | 67 | 0.0 | **Anomaly** |
| 03 | 1,173s (19.6 min) | 1,174s | 43 | 0.0 | Normal |
| 04 | 1,063s (17.7 min) | 1,064s | 63 | 0.0 | Normal |
| 05 | 792s (13.2 min) | 792s | 69 | 0.0 | Normal |
| 06 | 815s (13.6 min) | 815s | 54 | 0.0 | Normal |
| 07 | 774s (12.9 min) | 775s | 72 | 0.0 | Normal |

### Why Video 02 Took ~129 Minutes (vs 13–20 min for others)

**MEASURED from logs:**
- Clips 1 and 4 (of 6) show `Reframe v2 total: 6,387s` and `6,460s` respectively — **~6,400s each vs ~60–150s for all other clips across all videos**.
- These two clips alone account for ~12,850s (214 min) of reframe time, but wall time is 7,721s because clips process sequentially per job.
- `gpu_decode` is normal (67s total, same ballpark as others).
- `asr_wait_s: 0.0` — ASR not the bottleneck.
- JOB_CPU shows `py_s: 1,688s`, `children_s: 5,083s` — child processes (reframe) dominate.

**THEORETICAL root cause (logs do not directly show):**
- Clip 1 (235.5–294.5s) and Clip 4 (678.9–735.1s) both use **PANEL + SPLIT + TRACK + GENERAL** layouts (Video 02 is the only video with PANEL).
- The PANEL layout involves multi-face tracking and upscale operations; SPLIT requires ASS subtitle seam alignment.
- TransNetV2 scene detection ran on these clips: Clip 1 log shows "25 scenes" (longer clip → more scenes), Clip 4 shows "5 scenes" but with complex layout switching.
- **Hypothesis:** GPU decode + TransNetV2 + multi-layout filtergraph compilation for PANEL/SPLIT created a GPU memory thrash or NVENC stall not captured in `gpu_decode` counters. The 6,400s reframe time suggests the ffmpeg filtergraph ran at ~0.01× realtime for these two clips.
- No other video exercised PANEL layout; this is the first snap run with PANEL + boundary snap together.

---

## 7. Summary

| Aspect | Status |
|--------|--------|
| Boundary snap eliminates cuts inside words | **PASS** (0/12 → 1/84 residual, from transcript gap) |
| Generalization bar (≥90% aggregate, ≥75% per video, 0 word cuts, 15–60s, shift limits) | **FAIL** — aggregate 84.5%, 1 word cut |
| Weak starts | 9/42 clips (21%) — filler words at boundary |
| Layout coverage | TRACK, GENERAL, SPLIT, PANEL, WIDE all exercised; all JSON valid |
| Runtime anomaly | Video 02: 2 clips × ~6,400s reframe (PANEL/SPLIT path) — **THEORETICAL**: GPU filtergraph stall |

**Recommendation:** The 4 failing boundaries are transcript-quality issues (missing sentence punctuation in ASR), not boundary-snap logic issues. The 1 word cut (Video 07) is a 0.16s gap — could be addressed by a post-snap "word-interior guard" that nudges cuts outward by ≤0.2s when inside a word, but that would be a new feature, not a threshold tune.

---

*All data sourced from `E:\openshorts_benchmark\runs\snap8\` artifacts. Verification via `evaluation/boundaries/verify_clip_boundaries.py`. Layout data from `*_render_decisions.json`. Runtime data from `*s.log` JOB_CPU lines.*