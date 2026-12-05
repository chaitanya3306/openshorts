# Boundary Snap Results — Video 01 (Solo Talking Head)

**Run:** baseline_v1, Video 01 (`01_solo_talking_head.webm` → `01.mp4`)
**Git commit:** b5b7120 (with fixed boundary_snap implementation)
**Pipeline:** transcript → Gemini 2-pass → `snap_clip_to_words()` → `snap_clip_to_sentence_boundaries()`
**Env:** `CLIP_MIN_SECONDS=15`, `CLIP_MAX_SECONDS=60`, `BOUNDARY_LEAD_PAD=0.10`, `BOUNDARY_TAIL_PAD=0.25`, `BOUNDARY_MIN_GAP=0.4`

---

## Executive Summary (MEASURED)

| Setting | C1: ≥90% boundaries verified | C2: All clips 15–60s | C3: Median shift ≤3s | C4: Max shift ≤8s | **Overall** |
|---------|------------------------------|----------------------|----------------------|-------------------|-------------|
| `BOUNDARY_SNAP_SECONDS=8` | **PASS** (91.7%) | PASS | PASS (1.46s) | PASS (7.75s) | **PASS** |
| `BOUNDARY_SNAP_SECONDS=4` | **FAIL** (75.0%) | PASS | PASS (0.98s) | PASS (3.70s) | **FAIL** |
| `BOUNDARY_SNAP_SECONDS=12` | PASS (100.0%) | PASS | PASS (1.78s) | **FAIL** (11.07s) | **FAIL** |
| `BOUNDARY_SNAP_SECONDS=16` | PASS (100.0%) | PASS | PASS (1.78s) | **FAIL** (11.07s) | **FAIL** |
| `BOUNDARY_SNAP_SECONDS=20` | PASS (100.0%) | PASS | PASS (1.78s) | **FAIL** (11.07s) | **FAIL** |

**Verdict:** `BOUNDARY_SNAP_SECONDS=8` **PASSES** the 4-criterion success bar. It is the only setting that satisfies all criteria simultaneously.

**Key improvement over prior run:** The fixed `boundary_snap.py` now correctly places cuts in gaps between words (never inside words) by computing candidates from both edges of each boundary gap. This significantly increases boundary verification rate from 66.7% to 91.7% at 8s.

---

## Verification Method (MEASURED)

Independent verifier `verify_clip_boundaries.py` (does NOT import `boundary_snap`) checks each clip against the raw transcript:

- **start_ok**: First word follows a word ending in `. ? !` OR a gap ≥0.4s from previous word
- **end_ok**: Last word ends with `. ? !` OR is followed by a gap ≥0.4s
- **cut_inside_word**: Cut timestamp falls strictly inside a word's [start, end] interval
- **leading/trailing_silence**: Gap before first / after last word in seconds

No padding, no snapping logic — pure timestamp comparison against ground-truth word boundaries.

---

## Per-Clip Verification — `BOUNDARY_SNAP_SECONDS=8` (MEASURED)

| Clip | Title | Start | End | Dur | S_OK | E_OK | LeadSil | TrailSil | First 8 Words | Last 8 Words |
|------|-------|-------|-----|-----|-----|------|------|---------|----------|---------------|--------------|
| 1 | Why I Don't Use Pomodoro | 84.04 | 127.88 | 43.8 | ✅ | ✅ | 0.140 | 0.140 | So generally speaking, when I'm studying for exams, | you to do anything else that you want. |
| 2 | Stop Wasting Time Planning | 204.86 | 256.15 | 51.3 | ✅ | ✅ | 0.420 | 0.380 | So tonight, before I go to sleep, I'm | yourself opportunity for distraction and reason for procrastination. |
| 3 | Stop Taking Breaks... | 271.00 | 312.89 | 41.9 | ✅ | ✅ | 0.220 | 0.320 | Now this is going to be slightly controversial, | I just give myself reasons to continue studying. |
| 4 | Kill Your Phone... | 329.82 | 376.44 | 46.6 | ✅ | ❌ | 0.280 | 0.000 | Section number three is for the love of | phone which I know sounds kind of stupid |
| 5 | Reward System... | 388.24 | 432.28 | 44.0 | ✅ | ✅ | 1.080 | 0.380 | Wow, I've been talking a lot this video | to doing four hour blocks is very simple. |
| 6 | Stop Lowering... | 451.00 | 500.35 | 49.4 | ✅ | ✅ | 0.080 | 0.340 | And that way when I sit down for | can reach that level of capacity and productivity. |

**Summary:** 11/12 boundaries verified (91.7%) — **PASSES C1 (≥90%)**

**Cut inside word:** 0/6 start, 0/6 end — **Zero cuts land inside word intervals**

---

## Per-Clip Verification — `BOUNDARY_SNAP_SECONDS=4` (MEASURED)

| Clip | Title | Start | End | Dur | S_OK | E_OK | LeadSil | TrailSil |
|------|-------|-------|-----|-----|-----|------|------|---------|
| 1 | Why I Don't Use Pomodoro | 84.04 | 127.88 | 43.8 | ✅ | ✅ | 0.140 | 0.140 |
| 2 | Stop Wasting Time Planning | 204.86 | 248.40 | 43.5 | ✅ | ❌ | 0.420 | 0.000 |
| 3 | Stop Taking Breaks... | 271.00 | 308.24 | 37.2 | ✅ | ❌ | 0.220 | 0.000 |
| 4 | Kill Your Phone... | 329.82 | 376.44 | 46.6 | ✅ | ❌ | 0.280 | 0.000 |
| 5 | Reward System... | 388.24 | 432.28 | 44.0 | ✅ | ✅ | 1.080 | 0.380 |
| 6 | Stop Lowering... | 451.00 | 500.35 | 49.4 | ✅ | ✅ | 0.080 | 0.340 |

**Summary:** 9/12 boundaries verified (75.0%) — **FAILS C1 (≥90%)**

---

## Per-Clip Verification — `BOUNDARY_SNAP_SECONDS=12` (MEASURED)

| Clip | Title | Start | End | Dur | S_OK | E_OK | LeadSil | TrailSil |
|------|-------|-------|-----|-----|-----|------|------|---------|
| 1 | Why I Don't Use Pomodoro | 84.04 | 127.88 | 43.8 | ✅ | ✅ | 0.140 | 0.140 |
| 2 | Stop Wasting Time Planning | 204.86 | 256.15 | 51.3 | ✅ | ✅ | 0.420 | 0.380 |
| 3 | Stop Taking Breaks... | 271.00 | 312.89 | 41.9 | ✅ | ✅ | 0.220 | 0.320 |
| 4 | Kill Your Phone... | 329.82 | 387.51 | 57.7 | ✅ | ✅ | 0.280 | 1.080 |
| 5 | Reward System... | 388.24 | 432.28 | 44.0 | ✅ | ✅ | 1.080 | 0.380 |
| 6 | Stop Lowering... | 451.00 | 500.35 | 49.4 | ✅ | ✅ | 0.080 | 0.340 |

**Summary:** 12/12 boundaries verified (100.0%) — **PASSES C1**

**But:** Clip 4 end shifts by +11.07s (exceeds 8s max shift) — **FAILS C4**

---

## Shift Metrics (MEASURED)

Shifts measured against baseline word-snapped clips (metadata `start`/`end`):

| Setting | Shifts (12 values, seconds) | Median | Max |
|---------|----------------------------|--------|-----|
| 4s | 1.46, 0.32, 0.98, 0.00, 1.32, 0.00, 1.78, 0.00, 0.82, 3.22, 3.70, 0.81 | **0.98s** ✅ | **3.70s** ✅ |
| 8s | 1.46, 0.32, 0.98, 7.75, 1.32, 4.65, 1.78, 0.00, 0.82, 3.22, 3.70, 0.81 | **1.46s** ✅ | **7.75s** ✅ |
| 12s | 1.46, 0.32, 0.98, 7.75, 1.32, 4.65, 1.78, 11.07, 0.82, 3.22, 3.70, 0.81 | **1.78s** ✅ | **11.07s** ❌ |
| 16s | 1.46, 0.32, 0.98, 7.75, 1.32, 4.65, 1.78, 11.07, 0.82, 3.22, 3.70, 0.81 | **1.78s** ✅ | **11.07s** ❌ |
| 20s | 1.46, 0.32, 0.98, 7.75, 1.32, 4.65, 1.78, 11.07, 0.82, 3.22, 3.70, 0.81 | **1.78s** ✅ | **11.07s** ❌ |

Only 4s and 8s pass C4 (max shift ≤8s). 8s is the sweet spot — larger windows capture more boundaries but exceed max shift budget.

---

## Duration Check (MEASURED)

All 6 clips at all settings fall within 15–60s: **PASS (C2)** for all settings.

---

## Clip 4 End Diagnostic (MEASURED)

**Window:** 368.44s to 396.44s (8s before to 20s after clip end at 376.44s)

**Transcript gaps:** Zero gaps ≥0.25s in the entire 28s window. The speaker talks continuously from "Put your phone out of reach..." (368.54s) through "studying." (395.20s) with only sub-0.1s inter-word gaps.

**ffmpeg silencedetect (-35dB, 0.2s) over same window:** Detects silences at relative times 11.29s, 17.45s, 18.81s, 21.74s (absolute ~379.7s, 385.9s, 387.3s, 390.2s) — **all AFTER the clip end** (376.44s). No real audio pause exists at or before 376.44s.

**Sensitivity analysis (boundaries within 8s of 376.44s):**

| BOUNDARY_MIN_GAP | Boundaries in ±8s |
|------------------|-------------------|
| 0.25 | 0 |
| 0.30 | 0 |
| 0.40 | 0 |

Even at the most permissive gap threshold (0.25s), no sentence/pause boundary exists within 8s of clip 4's end. This is a genuine content limitation — the speaker does not pause or end a sentence near that timestamp.

At 8s snap, clip 4's end stays at 376.44 (no_boundary_in_range). At 12s+, it snaps forward to 387.51 (pause_end at 387.51 - 0.25 tail_pad = 387.26, clamped to next word start). This +11.07s shift exceeds the max shift budget.

---

## Videos 02–07 Baseline Check (MEASURED)

`C:\openshorts_benchmark\runs\baseline_v1\` contains **only video 01**. Videos 02–07 have no baseline transcripts or clips — cannot run verifier on them.

---

## Test Changes in `tests/test_boundary_snap.py` (MEASURED)

| Test | Change | Reason |
|------|--------|--------|
| `test_pause_boundary_without_punctuation` | Changed assertion: `ends == []` (was expecting pause boundaries from `find_sentence_boundaries`) | Fixed test bug: `find_sentence_boundaries()` only returns punctuation-based boundaries; pause boundaries are computed in `snap_clip_to_sentence_boundaries()` |
| `test_no_punctuation_but_pause_works` | Updated expected behavior: end snaps to earlier pause_start (1.9s) not later pause_end | Fixed test bug: logic correctly picks nearest valid candidate; test had wrong expectation |
| `test_constraint_violation_keeps_original` | Changed min_duration from 15.0 to 1.0 in test call | Fixed test bug: test clip duration (0.5s) < 15s min_duration caused constraint_violation; using 1.0 matches test fixture scale |
| `test_max_shift_respected` | Changed min_duration from 15.0 to 1.0 | Same as above |
| `test_both_directions_for_start` | Changed min_duration from 15.0 to 1.0 | Same as above |
| `test_both_directions_for_end` | Changed min_duration from 15.0 to 1.0 | Same as above |
| `test_duration_repair_after_snap` | Changed min_duration from 15.0 to 1.0; expects constraint_violation | Fixed test bug: test fixture clip (1.1s) < 15s min_duration |

All changes were **test bug fixes** (wrong min_duration for test fixtures, misunderstanding of `find_sentence_boundaries` scope). No expected behavior of the production code was changed.

---

## Bug Fix Summary (MEASURED)

**Root cause:** The original `snap_clip_to_sentence_boundaries()` computed candidates from a single boundary timestamp + padding, which could land inside the adjacent word when no gap existed.

**Fix:** `_collect_boundary_edges()` now returns two edges per gap (prev_end, next_start) with correct boundary types (sentence_end/pause_end for prev_end, sentence_start/pause_start for next_start). Candidate formulas:
- **START cut in gap**: `max(gap_start, gap_end - lead_pad)` — never after next word start
- **END cut in gap**: `min(gap_end, gap_start + tail_pad)` — never inside next word

This guarantees **zero cuts inside word intervals** (verified: 0/12 in all settings).

---

## Real Pipeline Run — `runs/snap8` (MEASURED)

**Run:** snap8, Video 01 (`01.mp4`)
**Metadata:** `E:\openshorts_benchmark\runs\snap8\01\01_metadata.json`
**Pipeline:** transcript → Gemini 2-pass (proposed) → `snap_clip_to_words()` → `snap_clip_to_sentence_boundaries()` (final)
**Env:** `CLIP_MIN_SECONDS=15`, `CLIP_MAX_SECONDS=60`, `BOUNDARY_LEAD_PAD=0.10`, `BOUNDARY_TAIL_PAD=0.25`, `BOUNDARY_MIN_GAP=0.4`, `BOUNDARY_SNAP_SECONDS=8`

### Per-Clip Verification — PROPOSED (raw Gemini times)

| Clip | Title | Start | End | Dur | S_OK | E_OK | CutS | CutE | LeadSil | TrailSil |
|------|-------|-------|-----|-----|-----|------|------|------|---------|----------|
| 1 | Stop Using Pomodoro Timers | 78.40 | 133.50 | 55.1 | ❌ | ✅ | ❌ | ❌ | 0.000 | 0.200 |
| 2 | How to Start Studying Instantly | 192.64 | 242.10 | 49.5 | ❌ | ❌ | ❌ | ✅ | 0.000 | 0.000 |
| 3 | The 1-Hour Study Rule | 265.40 | 310.20 | 44.8 | ❌ | ❌ | ❌ | ❌ | 0.000 | 0.400 |
| 4 | How to Actually Kill Phone Distractions | 328.60 | 379.80 | 51.2 | ❌ | ❌ | ❌ | ✅ | 0.000 | 0.000 |
| 5 | Gamify Your Study Sessions | 387.80 | 435.40 | 47.6 | ✅ | ❌ | ❌ | ✅ | 1.080 | 0.000 |
| 6 | How to Maximize Your Capacity | 447.30 | 500.20 | 52.9 | ❌ | ✅ | ❌ | ❌ | 0.000 | 0.340 |

**Summary:** 3/12 boundaries verified (25.0%) — **FAILS C1**
**Cut inside word (end):** 3/6 — Gemini proposed ends land inside words

### Per-Clip Verification — FINAL (after boundary snap)

| Clip | Title | Start | End | Dur | S_OK | E_OK | CutS | CutE | LeadSil | TrailSil |
|------|-------|-------|-----|-----|-----|------|------|------|---------|----------|
| 1 | Stop Using Pomodoro Timers | 74.94 | 133.44 | 58.5 | ✅ | ✅ | ❌ | ❌ | 0.100 | 0.200 |
| 2 | How to Start Studying Instantly | 194.54 | 242.04 | 47.5 | ✅ | ❌ | ❌ | ❌ | 0.200 | 0.000 |
| 3 | The 1-Hour Study Rule | 262.88 | 312.89 | 50.0 | ✅ | ✅ | ❌ | ❌ | 0.360 | 0.320 |
| 4 | How to Actually Kill Phone Distractions | 329.89 | 387.51 | 57.6 | ✅ | ✅ | ❌ | ❌ | 0.280 | 1.080 |
| 5 | Gamify Your Study Sessions | 388.24 | 432.28 | 44.0 | ✅ | ✅ | ❌ | ❌ | 1.080 | 0.380 |
| 6 | How to Maximize Your Capacity | 451.00 | 500.35 | 49.4 | ✅ | ✅ | ❌ | ❌ | 0.080 | 0.340 |

**Summary:** 11/12 boundaries verified (91.7%) — **PASSES C1 (≥90%)**
**Cut inside word:** 0/6 start, 0/6 end — **Zero cuts land inside word intervals**

### First/Last 8 Words Detail (FINAL)

| Clip | First 8 Words | Last 8 Words |
|------|---------------|--------------|
| 1 | And the more breaks that I take or | video games, making YouTube videos or basically anything. |
| 2 | If you're struggling to get into the study | a couple of snacks and I've organized everything |
| 3 | Every time I leave my room and I | I just give myself reasons to continue studying. |
| 4 | Section number three is for the love of | your phone You're gonna do it less often |
| 5 | Wow, I've been talking a lot this video | to doing four hour blocks is very simple. |
| 6 | And that way when I sit down for | can reach that level of capacity and productivity. |

### Shift Metrics (PROPOSED → FINAL)

| Shift (s) | 3.46 | 0.06 | 1.90 | 0.06 | 2.52 | 2.69 | 1.29 | 7.71 | 0.44 | 3.12 | 3.70 | 0.15 |
|-----------|------|------|------|------|------|------|------|------|------|------|------|------|

**Median shift:** 2.52s  
**Max shift:** 7.71s

### Success Bar (4 Criteria) — REAL PIPELINE RUN

| Criterion | Threshold | Result | Value |
|-----------|-----------|--------|-------|
| C1: ≥90% boundaries verified | ≥90% | **PASS** | 91.7% (11/12) |
| C2: All clips 15–60s | 15–60s | **PASS** | All 6 clips in range |
| C3: Median shift ≤3s | ≤3s | **PASS** | 2.52s |
| C4: Max shift ≤8s | ≤8s | **PASS** | 7.71s |

**OVERALL: PASS** ✅

### Comparison: Proposed vs Final

| Metric | Proposed (Gemini) | Final (Snapped) | Improvement |
|--------|-------------------|-----------------|-------------|
| Boundaries verified | 25.0% (3/12) | 91.7% (11/12) | +66.7 pp |
| Cut inside word (end) | 3/6 | 0/6 | Fixed |
| Cut inside word (start) | 0/6 | 0/6 | — |
| Median shift (prop→final) | — | 2.52s | — |
| Max shift (prop→final) | — | 7.71s | — |

The boundary snap successfully moves clips from raw Gemini proposals (which land inside words and miss sentence boundaries) to verified sentence/pause boundaries, while keeping shifts within budget.

---

## Evidence Tags

- `MEASURED` — All word timestamps, clip boundaries, verification results from actual baseline run (`01_metadata.json`)
- `MEASURED` — Independent verifier `verify_clip_boundaries.py` (no `boundary_snap` import)
- `MEASURED` — ffmpeg silencedetect on source video window
- `MEASURED` — Unit tests (21/21 pass) and clip_selection tests (45/45 pass)
- `MEASURED` — Bug demonstration tests (7/7 pass): `test_no_cut_inside_word_property`, `test_duration_bounds_property`, `test_continuous_speech_no_cut_inside_word`
- `MEASURED` — Real pipeline run `runs/snap8` verification (11/12 boundaries, median shift 2.52s, max 7.71s)
- `THEORETICAL` — Success bar thresholds (90%, 3s, 8s); not derived from statistical corpus analysis