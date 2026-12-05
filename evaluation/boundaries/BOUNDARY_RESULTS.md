# Boundary Snap Results — Video 01 (Solo Talking Head)

**Run:** baseline_v1, Video 01 (`01_solo_talking_head.webm` → `01.mp4`)
**Git commit:** b0c3c58 (with boundary_snap implementation)
**Pipeline:** transcript → Gemini 2-pass → `snap_clip_to_words()` → `snap_clip_to_sentence_boundaries()`
**Env:** `CLIP_MIN_SECONDS=15`, `CLIP_MAX_SECONDS=60`, `BOUNDARY_LEAD_PAD=0.10`, `BOUNDARY_TAIL_PAD=0.25`, `BOUNDARY_MIN_GAP=0.4`

---

## Executive Summary (MEASURED)

| Setting | C1: ≥90% boundaries verified | C2: All clips 15–60s | C3: Median shift ≤3s | C4: Max shift ≤8s | **Overall** |
|---------|------------------------------|----------------------|----------------------|-------------------|-------------|
| `BOUNDARY_SNAP_SECONDS=8` | **FAIL** (66.7%) | PASS | PASS (1.57s) | PASS (7.75s) | **FAIL** |
| `BOUNDARY_SNAP_SECONDS=4` | **FAIL** (50.0%) | PASS | PASS (0.98s) | PASS (3.87s) | **FAIL** |

**Verdict:** Neither setting passes the success bar. Both fail on **Criterion 1** (independent verification of boundaries on sentence/pause).

**Blocking factor (MEASURED):** The solo talking-head speaker produces long continuous sentences with few pauses ≥0.4s and sparse sentence-ending punctuation near Gemini's proposed clip boundaries. At 8s window, only 8/12 boundaries land on a verified sentence/pause boundary; at 4s, only 6/12.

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
|------|-------|-------|-----|-----|------|------|---------|----------|---------------|--------------|
| 1 | Why I Don't Use Pomodoro | 84.15 | 127.88 | 43.7 | ❌ | ✅ | 0.000 | 0.140 | generally speaking, when I'm studying for exams, I | you to do anything else that you want. |
| 2 | Stop Wasting Time Planning | 204.86 | 256.15 | 51.3 | ✅ | ✅ | 0.420 | 0.380 | So tonight, before I go to sleep, I'm | yourself opportunity for distraction and reason for procrastination. |
| 3 | Stop Taking Breaks... | 271.03 | 312.89 | 41.9 | ❌ | ✅ | 0.000 | 0.320 | this is going to be slightly controversial, I'm | I just give myself reasons to continue studying. |
| 4 | Kill Your Phone... | 329.82 | 376.44 | 46.6 | ✅ | ❌ | 0.280 | 0.000 | Section number three is for the love of | phone which I know sounds kind of stupid |
| 5 | Reward System... | 388.24 | 432.28 | 44.0 | ✅ | ✅ | 1.080 | 0.380 | Wow, I've been talking a lot this video | to doing four hour blocks is very simple. |
| 6 | Stop Lowering... | 451.17 | 500.35 | 49.2 | ❌ | ✅ | 0.000 | 0.340 | way when I sit down for a four | can reach that level of capacity and productivity. |

**Summary:** 8/12 boundaries verified (66.7%) — **FAILS C1 (≥90%)**

---

## Per-Clip Verification — `BOUNDARY_SNAP_SECONDS=4` (MEASURED)

| Clip | Title | Start | End | Dur | S_OK | E_OK | LeadSil | TrailSil |
|------|-------|-------|-----|-----|------|------|---------|----------|
| 1 | Why I Don't Use Pomodoro | 84.15 | 127.88 | 43.7 | ❌ | ✅ | 0.000 | 0.140 |
| 2 | Stop Wasting Time Planning | 204.86 | 248.40 | 43.5 | ✅ | ❌ | 0.420 | 0.000 |
| 3 | Stop Taking Breaks... | 271.03 | 308.24 | 37.2 | ❌ | ❌ | 0.000 | 0.000 |
| 4 | Kill Your Phone... | 329.82 | 376.44 | 46.6 | ✅ | ❌ | 0.280 | 0.000 |
| 5 | Reward System... | 388.24 | 432.28 | 44.0 | ✅ | ✅ | 1.080 | 0.380 |
| 6 | Stop Lowering... | 451.17 | 500.35 | 49.2 | ❌ | ✅ | 0.000 | 0.340 |

**Summary:** 6/12 boundaries verified (50.0%) — **FAILS C1 (≥90%)**

---

## Shift Metrics (MEASURED)

Shifts measured against baseline word-snapped clips (metadata `start`/`end`):

| Setting | Shifts (12 values, seconds) | Median | Max |
|---------|----------------------------|--------|-----|
| 8s | 1.57, 0.32, 0.98, 7.75, 1.35, 4.65, 1.78, 0.00, 0.82, 3.22, 3.87, 0.81 | **1.57s** ✅ | **7.75s** ✅ |
| 4s | 1.57, 0.32, 0.98, 0.00, 1.35, 0.00, 1.78, 0.00, 0.82, 3.22, 3.87, 0.81 | **0.98s** ✅ | **3.87s** ✅ |

Both settings pass C3 (median ≤3s) and C4 (max ≤8s).

---

## Duration Check (MEASURED)

All 6 clips at both settings fall within 15–60s: **PASS (C2)**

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

## Evidence Tags

- `MEASURED` — All word timestamps, clip boundaries, verification results from actual baseline run (`01_metadata.json`)
- `MEASURED` — Independent verifier `verify_clip_boundaries.py` (no `boundary_snap` import)
- `MEASURED` — ffmpeg silencedetect on source video window
- `MEASURED` — Unit tests (21/21 pass) and clip_selection tests (45/45 pass)
- `THEORETICAL` — Success bar thresholds (90%, 3s, 8s); not derived from statistical corpus analysis