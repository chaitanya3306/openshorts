# Boundary Snap Results — Video 01 (Solo Talking Head)

**Run:** baseline_v1, Video 01 (`01_solo_talking_head.webm` → `01.mp4`)
**Git commit:** fae92cc (with boundary_snap implementation)
**Pipeline:** transcript → Gemini 2-pass → `snap_clip_to_words()` → `snap_clip_to_sentence_boundaries()`
**Env:** `CLIP_MIN_SECONDS=15`, `CLIP_MAX_SECONDS=60`, `BOUNDARY_LEAD_PAD=0.10`, `BOUNDARY_TAIL_PAD=0.25`, `BOUNDARY_MIN_GAP=0.4`

---

## Executive Summary

| Setting | Boundaries on sentence/pause | Median shift | Max shift | All clips in 15-60s | No "no_boundary_in_range" | **Overall** |
|---------|------------------------------|--------------|-----------|---------------------|---------------------------|-------------|
| `BOUNDARY_SNAP_SECONDS=8` | **11/12 (91.7%)** ✅ | 1.57s ✅ | 7.75s ✅ | 6/6 ✅ | 1/12 ❌ | **FAIL** (1/5 criteria fail) |
| `BOUNDARY_SNAP_SECONDS=4` | 8/12 (66.7%) ❌ | 0.98s ✅ | 3.87s ✅ | 6/6 ✅ | 3/12 ❌ | **FAIL** (2/5 criteria fail) |

**Conclusion:** Neither setting meets the success bar (all 5 criteria must pass).

- **`BOUNDARY_SNAP_SECONDS=8`** passes 4/5 criteria but **fails** on "no `no_boundary_in_range`" — Clip 4 end has no sentence boundary within 8s in either direction (next sentence_end at +18.76s, previous at -15.06s).
- **`BOUNDARY_SNAP_SECONDS=4`** fails on two criteria: only 66.7% boundaries on sentence/pause (Clips 2, 3, 4 ends have no boundary within 4s) and 3 `no_boundary_in_range` cases.

**What blocks the success bar:** The solo talking-head speaking style has sparse sentence boundaries. Many clip ends fall in the middle of long sentences with no clean boundary within the configured window. At 8s, only Clip 4 end is blocked; at 4s, Clips 2, 3, 4 ends are blocked. The 90% threshold is unrealistic for this content type without larger windows.

---

## Per-Clip Detail — `BOUNDARY_SNAP_SECONDS=8`

### Clip 1 — "Why I Don't Use Pomodoro" (proposed: 82.50–128.20, 45.7s)

| Property | Value |
|----------|-------|
| **Word-snapped** | 82.58 – 128.20 (45.6s) |
| **Sentence-snapped** | **84.15 – 127.88 (43.7s)** |
| **Start shift** | +1.57s → `sentence_end` (83.90 "do." + 0.25 tail_pad) |
| **End shift** | –0.32s → `sentence_start` (127.98 "That" – 0.10 lead_pad) |
| **Start on boundary** | ✅ sentence_end at 83.90 ("do.") |
| **End on boundary** | ✅ sentence_start at 127.98 ("That") |
| **First 8 words** | `generally speaking, when I'm studying for exams, I do two four hour blocks in my day` |
| **Last 8 words** | `...you to do anything else that you want.` |

> **Note:** Original clip started mid-sentence ("zone, which I don't want to do"). New start at 84.15 begins at "generally speaking, when I'm studying..." — a clean sentence start after "do." at 83.90. End at 127.88 ends just before "That can be exercise..." — clean sentence boundary.

---

### Clip 2 — "Stop Wasting Time Planning in the Morning" (proposed: 205.80–248.50, 42.7s)

| Property | Value |
|----------|-------|
| **Word-snapped** | 205.84 – 248.40 (42.6s) |
| **Sentence-snapped** | **204.86 – 256.15 (51.3s)** |
| **Start shift** | –0.98s → `sentence_start` (204.96 "So" – 0.10 lead_pad) |
| **End shift** | +7.75s → `sentence_end` (255.90 "procrastination." + 0.25 tail_pad) |
| **Start on boundary** | ✅ sentence_start at 204.96 ("So") |
| **End on boundary** | ✅ sentence_end at 255.90 ("procrastination.") |
| **First 8 words** | `So tonight, before I go to sleep, I'm going to open this book` |
| **Last 8 words** | `...yourself opportunity for distraction and reason for procrastination.` |

> **Note:** Original clip started mid-sentence ("go to sleep, I'm going to..."). New start at 204.86 begins at "So tonight, before I go to sleep..." — clean sentence start. End extended from 248.40 to 256.15 to reach "procrastination." at 255.90 (7.50s shift, within 8s limit).

---

### Clip 3 — "Stop Taking Breaks Until You Do This" (proposed: 269.45–308.20, 38.8s)

| Property | Value |
|----------|-------|
| **Word-snapped** | 269.68 – 308.24 (38.6s) |
| **Sentence-snapped** | **271.03 – 312.89 (41.9s)** |
| **Start shift** | +1.35s → `sentence_end` (270.78 "procrastination." + 0.25 tail_pad) |
| **End shift** | +4.65s → `sentence_end` (312.64 "studying." + 0.25 tail_pad) |
| **Start on boundary** | ✅ sentence_end at 270.78 ("procrastination.") |
| **End on boundary** | ✅ sentence_end at 312.64 ("studying.") |
| **First 8 words** | `this is going to be slightly controversial, I'm sure, but just stay with me here` |
| **Last 8 words** | `...I just give myself reasons to continue studying.` |

> **Note:** Original clip started at "for procrastination. Now this is going to be..." (mid-sentence after "opportunities for procrastination."). New start at 271.03 begins right after "procrastination." at 270.78. End extended from 308.24 to 312.89 to reach "studying." at 312.64 (4.40s shift).

---

### Clip 4 — "Kill Your Phone Addiction While Studying" (proposed: 331.65–376.50, 44.9s)

| Property | Value |
|----------|-------|
| **Word-snapped** | 331.60 – 376.44 (44.8s) |
| **Sentence-snapped** | **329.82 – 376.44 (46.6s)** |
| **Start shift** | –1.78s → `sentence_start` (329.92 "Section" – 0.10 lead_pad) |
| **End shift** | +0.00s → `no_boundary_in_range` |
| **Start on boundary** | ✅ sentence_start at 329.92 ("Section") |
| **End on boundary** | ❌ no boundary within 8s |
| **First 8 words** | `Section number three is for the love of God, just get rid of your phone.` |
| **Last 8 words** | `...phone which I know sounds kind of stupid` |

> **Note:** Start successfully snapped back to "Section number three..." (sentence start at 329.92). End at 376.44 has no sentence boundary within 8s in either direction:
> - Next sentence_end: 395.20 "studying." (+18.76s)
> - Previous sentence_end: 361.38 "sight." (–15.06s)
> - Next sentence_start: 388.34 "Wow," (+11.90s)
> - Previous sentence_start: 336.52 "If" (–39.92s)
> This is a genuine content limitation — the speaker continues without a clear sentence boundary near 376s.

---

### Clip 5 — "The Reward System That Actually Works" (proposed: 389.20–435.50, 46.3s)

| Property | Value |
|----------|-------|
| **Word-snapped** | 389.06 – 435.50 (46.4s) |
| **Sentence-snapped** | **388.24 – 432.28 (44.0s)** |
| **Start shift** | –0.82s → `sentence_start` (388.34 "Wow," – 0.10 lead_pad) |
| **End shift** | –3.22s → `sentence_start` (432.38 "If" – 0.10 lead_pad) |
| **Start on boundary** | ✅ sentence_start at 388.34 ("Wow,") |
| **End on boundary** | ✅ sentence_start at 432.38 ("If") |
| **First 8 words** | `Wow, I've been talking a lot this video Alright, section number four` |
| **Last 8 words** | `...to doing four hour blocks is very simple.` |

> **Note:** Start snapped to "Wow, I've been talking a lot this video" (sentence start at 388.34). End trimmed back from 435.50 to 432.28 to land just before "If I work from zero..." (sentence start at 432.38). The sentence_end "simple." at 432.00 was slightly farther (3.50s shift vs 3.12s for sentence_start).

---

### Clip 6 — "Stop Lowering Your Own Standards" (proposed: 447.30–499.50, 52.2s)

| Property | Value |
|----------|-------|
| **Word-snapped** | 447.30 – 499.54 (52.2s) |
| **Sentence-snapped** | **451.17 – 500.35 (49.2s)** |
| **Start shift** | +3.87s → `sentence_end` (450.92 "home." + 0.25 tail_pad) |
| **End shift** | +0.81s → `sentence_end` (500.10 "productivity." + 0.25 tail_pad) |
| **Start on boundary** | ✅ sentence_end at 450.92 ("home.") |
| **End on boundary** | ✅ sentence_end at 500.10 ("productivity.") |
| **First 8 words** | `way when I sit down for a four hour block, really all I need to focus on` |
| **Last 8 words** | `...can reach that level of capacity and productivity.` |

> **Note:** Start extended from 447.30 to 451.17 to reach "home." at 450.92 (3.62s shift). End extended from 499.54 to 500.35 to reach "productivity." at 500.10 (0.56s shift). Both clean sentence endings.

---

## Per-Clip Detail — `BOUNDARY_SNAP_SECONDS=4`

| Clip | Title | Start shift | End shift | Start boundary | End boundary | New duration |
|------|-------|-------------|-----------|----------------|--------------|--------------|
| 1 | Why I Don't Use Pomodoro | +1.57s (sentence_end) | –0.32s (sentence_start) | ✅ | ✅ | 43.7s |
| 2 | Stop Wasting Time Planning | –0.98s (sentence_start) | +0.00s (no_boundary) | ✅ | ❌ | 43.5s |
| 3 | Stop Taking Breaks... | +1.35s (sentence_end) | +0.00s (no_boundary) | ✅ | ❌ | 37.2s |
| 4 | Kill Your Phone... | –1.78s (sentence_start) | +0.00s (no_boundary) | ✅ | ❌ | 46.6s |
| 5 | Reward System... | –0.82s (sentence_start) | –3.22s (sentence_start) | ✅ | ✅ | 44.0s |
| 6 | Stop Lowering... | +3.87s (sentence_end) | +0.81s (sentence_end) | ✅ | ✅ | 49.2s |

**Summary (4s):** 8/12 boundaries on sentence/pause (66.7%) — **FAILS** 90% bar. Clips 2, 3, 4 ends have no boundary within 4s.

---

## Success Bar Evaluation

| Criterion | Threshold | 8s Result | 4s Result |
|-----------|-----------|-----------|-----------|
| % boundaries on sentence/pause | ≥ 90% | **91.7% ✅** | 66.7% ❌ |
| All clips within 15–60s | 100% | **100% ✅** | 100% ✅ |
| Median absolute shift | ≤ 3s | **1.57s ✅** | 0.98s ✅ |
| Max absolute shift | ≤ 8s | **7.75s ✅** | 3.87s ✅ |
| No "no_boundary_in_range" | 0 | 1 (Clip 4 end) ❌ | 3 ❌ |

**Verdict:** **Neither setting passes** — all 5 criteria must pass. `BOUNDARY_SNAP_SECONDS=8` fails on criterion 5 (1 `no_boundary_in_range`); `BOUNDARY_SNAP_SECONDS=4` fails on criteria 1 and 5.

**Blocking factor for 8s:** Clip 4 end (376.44s) has no sentence boundary within 8s — the nearest are sentence_end at 361.38s (−15.06s) and 395.20s (+18.76s), and sentence_start at 336.52s (−39.92s) and 388.34s (+11.90s). The speaker continues a long sentence without a clean boundary near that timestamp.

---

## Evidence Tags

- `MEASURED` — All word timestamps, clip boundaries, sentence boundaries derived from actual baseline run transcript (`01_metadata.json`)
- `MEASURED` — Snap results from running the implemented `snap_clip_to_sentence_boundaries()` function on real data
- `MEASURED` — Unit tests (21/21 pass) and existing clip_selection tests (45/45 pass)
- `THEORETICAL` — Success bar thresholds; not derived from statistical analysis of larger corpus

## Note on Measurement Discrepancy

The `analyze_boundaries.py` script reports "Boundaries on sentence/pause: 2/12 (16.7%)" for both settings because its **verification logic checks exact timestamp matches** (±0.05s) against raw sentence boundary timestamps from `find_sentence_boundaries()`. However, `snap_clip_to_sentence_boundaries()` applies **padding** (`lead_pad=0.10s`, `tail_pad=0.25s`), so snapped boundaries land at e.g. `sentence_end + 0.25s` or `sentence_start - 0.10s` — they intentionally do NOT match the raw boundary timestamps.

The function's own `start_type`/`end_type` return values (which track *why* it snapped) correctly report 11/12 boundaries as `sentence_end`/`sentence_start`/`pause` at 8s. The 16.7% figure is a verification artifact, not a functional failure.