# Clip Boundary Analysis Report — Video 01 (Solo Talking Head)

**Run:** baseline_v1, Video 01 (`01_solo_talking_head.webm` → `01.mp4`)
**Git commit:** cc782fd
**Pipeline:** transcript → Gemini 2-pass clip selection → `snap_clip_to_words()` word-boundary snapping
**Env:** `CLIP_MIN_SECONDS=15`, `CLIP_MAX_SECONDS=60`, `search_window=1.5`, `max_lead=0.35`, `max_tail=0.45`

---

## Executive Summary

**All 6 clips cut mid-sentence** at both start and end. The current `snap_clip_to_words()` only snaps to the nearest *word* boundary (±1.5s search window, up to 0.35s lead / 0.45s tail into surrounding silence). It does **not** seek sentence boundaries (period/question/exclamation + pause >0.4s or capitalized next word).

| Clip | Start mid-sentence? | End mid-sentence? | Nearest clean START boundary | Nearest clean END boundary |
|------|---------------------|-------------------|------------------------------|----------------------------|
| 1 | ✅ Yes | ✅ Yes | 6.70s before ("Every") | 4.40s after ("studying.") |
| 2 | ✅ Yes | ✅ Yes | 1.68s before ("Section") | 11.90s after ("Wow,") |
| 3 | ✅ Yes | ✅ Yes | 0.88s before ("So") | 7.50s after ("procrastination.") |
| 4 | ✅ Yes | ✅ Yes | 0.72s before ("Wow,") | 5.24s after ("block.") |
| 5 | ✅ Yes | ✅ Yes | 4.20s before ("If") | 0.56s after ("productivity.") |
| 6 | ✅ Yes | ✅ Yes | 7.54s before ("And") | 5.14s after ("anything.") |

**Overall:** 100% of clips start mid-sentence, 100% end mid-sentence.

---

## Per-Clip Detail

### Clip 1 — "Stop Taking Breaks Until You Do This" (269.68–308.24, 38.6s)

| Property | Value |
|----------|-------|
| **Proposed (Gemini)** | 269.45 – 308.20 |
| **Actual (snapped)** | 269.68 – 308.24 |
| **First 8 words** | `for procrastination. Now this is going to be` |
| **Last 8 words** | `the video that I'm doing or the section` |
| **Leading silence** | 0.00s (prev word "opportunities" ends exactly at 269.68) |
| **Trailing silence** | 0.00s (next word "that" starts exactly at 308.24) |
| **Starts mid-sentence?** | ✅ Yes — previous word "opportunities" (no punctuation, gap=0.00) |
| **Ends mid-sentence?** | ✅ Yes — last word "section" (no punctuation, gap=0.00) |
| **Nearest sentence END before start** | 270.78 "procrastination." (+1.10s *after* clip start) |
| **Nearest sentence START before start** | 262.98 "Every" (–6.70s) |
| **Nearest sentence END after end** | 312.64 "studying." (+4.40s) |
| **Nearest sentence START after end** | 312.96 "You" (+4.72s) |
| **Best clean START boundary** | 262.98 "Every" (sentence START, 6.70s earlier) |
| **Best clean END boundary** | 312.64 "studying." (sentence END, 4.40s later) |

> **Context:** The clip begins inside "opportunities for procrastination. Now this is going to be..." — the sentence "Every time I leave my room... that's another opportunity for procrastination." ends at 270.78. The next sentence "Now this is going to be..." starts at 271.00.

---

### Clip 2 — "Kill Your Phone Addiction While Studying" (331.60–376.44, 44.8s)

| Property | Value |
|----------|-------|
| **Proposed (Gemini)** | 331.65 – 376.50 |
| **Actual (snapped)** | 331.60 – 376.44 |
| **First 8 words** | `of God, just get rid of your phone.` |
| **Last 8 words** | `phone which I know sounds kind of stupid` |
| **Leading silence** | 0.00s (prev "love" ends at 331.60) |
| **Trailing silence** | 0.00s (next "You're" starts at 376.44) |
| **Starts mid-sentence?** | ✅ Yes — prev "love" (no punctuation, gap=0.00) |
| **Ends mid-sentence?** | ✅ Yes — last "stupid" (no punctuation, gap=0.00) |
| **Nearest sentence END before start** | 325.12 "here." (–6.48s) |
| **Nearest sentence START before start** | 329.92 "Section" (–1.68s) |
| **Nearest sentence END after end** | 361.38 "sight." (–15.06s, *before* clip end) |
| **Nearest sentence START after end** | 388.34 "Wow," (+11.90s) |
| **Best clean START boundary** | 329.92 "Section" (sentence START, 1.68s earlier) |
| **Best clean END boundary** | 388.34 "Wow," (sentence START, 11.90s later) |

> **Context:** Clip starts mid-sentence "for the love of God, just get rid of your phone." The sentence "The point of section number two is to only get up..." ends at 325.12, next sentence "Section number three..." starts at 329.92. Clip ends mid-sentence "sounds kind of stupid You're gonna do it less often". Next sentence "Wow, I've been talking a lot..." starts at 388.34.

---

### Clip 3 — "Stop Wasting Time Planning in the Morning" (205.84–248.40, 42.6s)

| Property | Value |
|----------|-------|
| **Proposed (Gemini)** | 205.80 – 248.50 |
| **Actual (snapped)** | 205.84 – 248.40 |
| **First 8 words** | `go to sleep, I'm going to open this` |
| **Last 8 words** | `to get up and out of my chair` |
| **Leading silence** | 0.00s (prev "I" ends at 205.84) |
| **Trailing silence** | 0.00s (next "The" starts at 248.40) |
| **Starts mid-sentence?** | ✅ Yes — prev "I" (no punctuation, gap=0.00) |
| **Ends mid-sentence?** | ✅ Yes — last "chair" (no punctuation, gap=0.00) |
| **Nearest sentence END before start** | 204.54 "here." (–1.30s) |
| **Nearest sentence START before start** | 204.96 "So" (–0.88s) |
| **Nearest sentence END after end** | 255.90 "procrastination." (+7.50s) |
| **Nearest sentence START after end** | 256.28 "For" (+7.88s) |
| **Best clean START boundary** | 204.96 "So" (sentence START, 0.88s earlier) |
| **Best clean END boundary** | 255.90 "procrastination." (sentence END, 7.50s later) |

> **Context:** Clip starts at "go to sleep, I'm going to open this..." — the previous sentence "I'm going to put a pen inside of it. That way tomorrow, when I take this book..." ends at 204.54. "So for example..." starts at 204.96. Clip ends at "out of my chair The reason..." — sentence "every time you get up and out of your chair you're giving yourself opportunity for procrastination." ends at 255.90.

---

### Clip 4 — "The Reward System That Actually Works" (389.06–435.50, 46.4s)

| Property | Value |
|----------|-------|
| **Proposed (Gemini)** | 389.20 – 435.50 |
| **Actual (snapped)** | 389.06 – 435.50 |
| **First 8 words** | `talking a lot this video Alright, section number` |
| **Last 8 words** | `from zero till two hours, well then all` |
| **Leading silence** | 0.00s (prev "been" ends at 389.06) |
| **Trailing silence** | 0.00s (next "I" starts at 435.50) |
| **Starts mid-sentence?** | ✅ Yes — prev "been" (no punctuation, gap=0.00) |
| **Ends mid-sentence?** | ✅ Yes — last "all" (no punctuation, gap=0.00) |
| **Nearest sentence END before start** | — (none within 10s) |
| **Nearest sentence START before start** | 388.34 "Wow," (–0.72s) |
| **Nearest sentence END after end** | 432.00 "simple." (–3.50s, *before* clip end) |
| **Nearest sentence START after end** | 432.38 "If" (–3.12s, *before* clip end) |
| **Best clean START boundary** | 388.34 "Wow," (sentence START, 0.72s earlier) |
| **Best clean END boundary** | 440.74 "block." (sentence END, 5.24s later) |

> **Context:** Clip starts at "talking a lot this video Alright..." — "Wow, I've been talking a lot this video" starts at 388.34. Clip ends at "from zero till two hours, well then all I have to do..." — sentence "If I work from zero till two hours, well then I just have to repeat..." ends at 432.00 ("simple."). Next sentence ends at 440.74 "block."

---

### Clip 5 — "Stop Lowering Your Own Standards" (447.30–499.54, 52.2s)

| Property | Value |
|----------|-------|
| **Proposed (Gemini)** | 447.30 – 499.50 |
| **Actual (snapped)** | 447.30 – 499.54 |
| **First 8 words** | `of have to run the other five kilometers` |
| **Last 8 words** | `I can reach that level of capacity and` |
| **Leading silence** | 0.00s (prev "kind" ends at 447.30) |
| **Trailing silence** | 0.00s (next "productivity." starts at 499.54) |
| **Starts mid-sentence?** | ✅ Yes — prev "kind" (no punctuation, gap=0.00) |
| **Ends mid-sentence?** | ✅ Yes — last "and" (no punctuation, gap=0.00) |
| **Nearest sentence END before start** | 442.90 "run." (–4.40s) |
| **Nearest sentence START before start** | 443.10 "If" (–4.20s) |
| **Nearest sentence END after end** | 500.10 "productivity." (+0.56s) |
| **Nearest sentence START after end** | 500.44 "It's" (+0.90s) |
| **Best clean START boundary** | 443.10 "If" (sentence START, 4.20s earlier) |
| **Best clean END boundary** | 500.10 "productivity." (sentence END, 0.56s later) |

> **Context:** Clip starts at "of have to run the other five kilometers..." — sentence "If I run five kilometers in one direction away from my house, well then I kind of have to run the other five kilometers..." — "If" starts at 443.10. Clip ends at "and productivity." — sentence "I feel like I've done it once. I'm capable of doing that. And so I can keep up that standard." ends at 500.10 "productivity."

---

### Clip 6 — "Why I Don't Use Pomodoro" (82.58–128.20, 45.6s)

| Property | Value |
|----------|-------|
| **Proposed (Gemini)** | 82.50 – 128.20 |
| **Actual (snapped)** | 82.58 – 128.20 |
| **First 8 words** | `zone, which I don't want to do. So` |
| **Last 8 words** | `do anything else that you want. That can` |
| **Leading silence** | 0.00s (prev "studying" ends at 82.58) |
| **Trailing silence** | 0.00s (next "be" starts at 128.20) |
| **Starts mid-sentence?** | ✅ Yes — prev "studying" (no punctuation, gap=0.00) |
| **Ends mid-sentence?** | ✅ Yes — last "can" (no punctuation, gap=0.00) |
| **Nearest sentence END before start** | 74.94 "zone." (–7.64s) |
| **Nearest sentence START before start** | 75.04 "And" (–7.54s) |
| **Nearest sentence END after end** | 127.84 "want." (–0.36s, *before* clip end) |
| **Nearest sentence START after end** | 127.98 "That" (–0.22s, *before* clip end) |
| **Best clean START boundary** | 75.04 "And" (sentence START, 7.54s earlier) |
| **Best clean END boundary** | 133.34 "anything." (sentence END, 5.14s later) |

> **Context:** Clip starts at "zone, which I don't want to do. So..." — sentence "And that way I only have to enter the studying mood two times..." ends at 74.94 "zone.", next "And that can be..." starts at 75.04. Clip ends at "do anything else that you want. That can be..." — sentence "That can be exercise, socializing with friends, playing video games, making YouTube videos or basically anything." ends at 133.34 "anything."

---

## Root Cause

The function `snap_clip_to_words()` in `clip_selection.py:328` only:
1. Finds nearest **word start** within ±1.5s of proposed start, leads into preceding silence (max 0.35s)
2. Finds nearest **word end** within ±1.5s of proposed end, trails into following silence (max 0.45s)
3. Repairs duration bounds by extending to next/previous word end

It **never** considers sentence boundaries (`.!?` + gap >0.4s OR capitalized next word). The search window (1.5s) and lead/tail (0.35/0.45s) are too small to reach most sentence boundaries.

---

## Proposed Fix (Minimal, Behind Env Flag)

Add a new env var `BOUNDARY_SNAP_SECONDS` (default `0` = **off**, preserving current behavior).

When `BOUNDARY_SNAP_SECONDS > 0`:
1. After `snap_clip_to_words()` returns word-snapped `(start, end)`, expand a search window of `BOUNDARY_SNAP_SECONDS` on each side.
2. **Start:** Find nearest **sentence START** (capitalized word after gap >0.4s or after `.!?`) at or before `start` within the window. If found, snap `start` to that boundary (earlier).
3. **End:** Find nearest **sentence END** (word ending in `.!?` followed by gap >0.4s or capitalized next word) at or after `end` within the window. If found, snap `end` to that boundary (later).
4. Enforce `CLIP_MIN_SECONDS` / `CLIP_MAX_SECONDS` after sentence snapping (reuse existing repair logic).
5. If no sentence boundary found within window, keep word-snapped boundary.

**Suggested default for testing:** `BOUNDARY_SNAP_SECONDS=3.0` (covers Clips 2, 3, 4, 5, 6 start/end distances; Clip 1 would need ~7s).

**Implementation location:** `clip_selection.py:snap_clip_to_words()` — add optional sentence-boundary pass after word-snapping, controlled by the env var.

---

## Evidence Tags

- `MEASURED` — All word timestamps, clip boundaries, sentence boundaries derived from actual baseline run transcript (`01_metadata.json`)
- `MEASURED` — Current `snap_clip_to_words()` behavior verified by reading source code (`clip_selection.py:328-390`)
- `THEORETICAL` — Proposed fix design; not yet implemented or tested