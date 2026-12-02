# PANEL Crop Positioning — Visual & Numerical Diagnostic

**Date:** 2026-12-02  
**Scope:** Compare VERTICAL_BIAS = 0.42, 0.35, 0.30 using real frames  
**Mode:** READ-ONLY — no production code changes

---

## Test Setup

| Parameter | Value |
|-----------|-------|
| Source video | `demo-openshorts.mp4` (1920×1080, 41.7s) |
| Frames tested | 25%, 50%, 75% (3 frames) |
| Person detector | YOLOv8n (class 0 = person) |
| PANEL tile size | 540×960 (2×2 grid) |
| PANEL_TIGHTNESS | 0.85 |
| NEIGHBOUR_GAP_FACTOR | 0.9 |

**Only 2 frames qualified for PANEL** (≥3 people well-separated):
- **Frame 50%:** 4 people, centres at x=[252, 500, 827, 981], gaps=[248, 248, 154, 154]
- **Frame 75%:** 4 people, centres at x=[477, 671, 939, 1065], gaps=[194, 194, 126, 126]

**Frame 25% had only 2 people** → not a PANEL scene.

---

## Key Finding: Neighbour-Gap Clamping Dominates

| Frame | Person | Gap (px) | Allowed crop_w | Resulting crop_h | Tile_h | Crop/Tile |
|-------|--------|----------|----------------|------------------|--------|-----------|
| 50% | P0,P1 | 248 | 222 | 396 | 960 | **41%** |
| 50% | P2,P3 | 154 | 138 | 244 | 960 | **25%** |
| 75% | P0,P1 | 194 | 174 | 308 | 960 | **32%** |
| 75% | P2,P3 | 126 | 112 | 200 | 960 | **21%** |

**The crop height (200–396px) is far smaller than person height (145–312px).**  
The crop CANNOT contain the full person — bias only chooses WHICH part is visible.

---

## Detailed Measurements

### Frame 50% — 4 People (tight spacing)

| Person | Person H (px) | Bias | Crop Y-range | Headroom | Body Room | Head Crop? | Body Crop? | Visible Fill |
|--------|--------------|------|--------------|----------|-----------|------------|------------|--------------|
| P0 (h=312) | 312 | 0.42 | [249, 645] | 10px | 74px | No | No | **78.8%** |
| | | 0.35 | [276, 672] | 0px | 101px | **Yes** | No | 74.5% |
| | | 0.30 | [296, 692] | 0px | 121px | **Yes** | No | 69.4% |
| P1 (h=173) | 173 | 0.42 | [180, 576] | 80px | 143px | No | No | **43.7%** |
| | | 0.35 | [207, 603] | 53px | 170px | No | No | 43.7% |
| | | 0.30 | [227, 623] | 33px | 190px | No | No | 43.7% |
| P2 (h=150) | 150 | 0.42 | [231, 475] | 27px | 67px | No | No | **61.5%** |
| | | 0.35 | [248, 492] | 10px | 84px | No | No | 61.5% |
| | | 0.30 | [260, 504] | 0px | 96px | **Yes** | No | 60.7% |
| P3 (h=305) | 305 | 0.42 | [288, 532] | 0px | 0px | **Yes** | **Yes** | 100%* |
| | | 0.35 | [305, 549] | 0px | 6px | **Yes** | No | 97.5% |
| | | 0.30 | [317, 561] | 0px | 18px | **Yes** | No | 92.6% |

*At bias 0.42, P3 is cropped at BOTH head and body — only middle portion visible.

### Frame 75% — 4 People (very tight spacing)

| Person | Person H (px) | Bias | Crop Y-range | Headroom | Body Room | Head Crop? | Body Crop? | Visible Fill |
|--------|--------------|------|--------------|----------|-----------|------------|------------|--------------|
| P0 (h=250) | 250 | 0.42 | [340, 648] | 4px | 54px | No | No | **81.2%** |
| | | 0.35 | [361, 669] | 0px | 75px | **Yes** | No | 75.6% |
| | | 0.30 | [377, 685] | 0px | 91px | **Yes** | No | 70.5% |
| P1 (h=145) | 145 | 0.42 | [283, 591] | 57px | 106px | No | No | **47.1%** |
| | | 0.35 | [304, 612] | 36px | 127px | No | No | 47.1% |
| | | 0.30 | [320, 628] | 20px | 143px | No | No | 47.1% |
| P2 (h=127) | 127 | 0.42 | [322, 522] | 21px | 52px | No | No | **63.5%** |
| | | 0.35 | [336, 536] | 7px | 66px | No | No | 63.5% |
| | | 0.30 | [346, 546] | 0px | 76px | **Yes** | No | 62.0% |
| P3 (h=239) | 239 | 0.42 | [373, 573] | 0px | 0px | **Yes** | **Yes** | 100%* |
| | | 0.35 | [387, 587] | 0px | 10px | **Yes** | No | 95.0% |
| | | 0.30 | [397, 597] | 0px | 20px | **Yes** | No | 90.0% |

---

## Aggregate Summary (8 people across 2 frames)

| Bias | Avg Visible Fill | Head Cropped | Body Cropped | Both Cropped |
|------|-----------------|--------------|--------------|--------------|
| **0.42** | **72.0%** | 2/8 (25%) | 2/8 (25%) | 2/8 (25%) |
| 0.35 | 69.8% | 4/8 (50%) | 0/8 (0%) | 0/8 (0%) |
| 0.30 | 67.0% | 6/8 (75%) | 0/8 (0%) | 0/8 (0%) |

---

## Critical Observations

### 1. The "Both Cropped" Problem at 0.42
At bias 0.42, **2 of 8 people (25%)** lose BOTH head and body — only their mid-torso is visible. This happens to the tallest people in the tightest crops (P3 in both frames).

### 2. The Trade-off
- **0.42:** Best average fill (72%), but 25% of people have both head AND body cropped
- **0.35:** Eliminates body cropping entirely, but increases head cropping to 50%
- **0.30:** Eliminates body cropping, but 75% of people lose headroom

### 3. Person Height Matters More Than Bias
Short people (P1: 173px, P2: 150px) fit easily in all crops → bias barely affects them (fill 43–61% constant).

Tall people (P0: 312px, P3: 305px) exceed crop height → bias determines what's visible.

### 4. No Single Bias Works for All
| Bias | Best For | Worst For |
|------|----------|-----------|
| 0.42 | Short people, balanced framing | Tall people in tight crops (double-crop) |
| 0.35 | Tall people (saves body), no body crops | 50% head-cropped |
| 0.30 | Maximum body room | 75% head-cropped |

### 5. 3-Person vs 4-Person Layouts
Both test frames had 4 people. The neighbour gaps were tight (126–248px), forcing small crops. With 3 people (wider gaps ~480px), crops would be larger (396px vs 244px), reducing the cropping problem.

---

## Visual Evidence

Generated comparison images:
- `panel_comparison_frame_50.jpg` — 4 people, gaps 248/154px
- `panel_comparison_frame_75.jpg` — 4 people, gaps 194/126px

Each shows: source frame with crop overlays (green=clean, orange=one crop, red=both crops) + per-person metrics.

---

## Recommendation

**Do NOT change VERTICAL_BIAS to a fixed 0.30.**

### Evidence Against Fixed 0.30:
1. **75% head-cropping rate** — most people lose forehead/hair
2. **Lower average fill** (67% vs 72%) — counter to the goal
3. **No body-cropping at 0.42 for short people** — only affects tall people in tight crops

### Evidence For Keeping 0.42 (or Adaptive):
1. **Highest average visible fill** (72%)
2. **Only 25% have any cropping** — and those are tall people in tight neighbour situations
3. **The real problem is neighbour-gap clamping**, not vertical bias

### Better Fix: Address Neighbour-Gap Clamping

The root cause: `NEIGHBOUR_GAP_FACTOR = 0.9` at `panel_layout.py:163` forces crop_w ≤ 0.9 × gap.

For tight podcast spacing (150px gaps), this forces crop_h ≈ 244px — too small for full bodies.

**Options:**
1. **Increase NEIGHBOUR_GAP_FACTOR** to 1.0 or 1.1 (allow slight shoulder overlap)
2. **Add minimum crop_h** floor (e.g., 400px) regardless of gap
3. **Make vertical bias adaptive**: bias = 0.42 for crop_h > 400px, 0.30 for crop_h < 300px

### If Bias Must Change: Use 0.35 as Compromise
- 0% body cropping (vs 25% at 0.42)
- 50% head cropping (vs 25% at 0.42)
- 69.8% avg fill (vs 72% at 0.42)
- Better than 0.30 on all counts

---

## Configurable Bias Justification

**Yes, a configurable bias is justified** — but not for the reason assumed.

The optimal bias depends on:
- **Neighbour spacing** (tight → lower bias; wide → higher bias)
- **Person height distribution** (tall-heavy → lower bias)
- **Scene type** (podcast: tight; panel show: wide)

A fixed bias cannot optimize all scenarios. An adaptive approach or env var for operator override is appropriate.

---

## Conclusion

| Setting | Verdict |
|---------|---------|
| Fixed 0.30 | ❌ Worse on all metrics |
| Fixed 0.35 | ⚠️ Compromise: trades head crops for body crops |
| **Fixed 0.42** | ✅ **Best overall** — highest fill, fewest total crops |
| **Adaptive/Env** | ✅ **Recommended** — let operator choose per content type |

**The diagnostic evidence does not support changing the default from 0.42.** The perceived "vertical fill problem" is actually a "neighbour-gap clamping problem" — the crops are too short to contain full bodies regardless of vertical positioning.

---

*This report is READ-ONLY. No production code has been modified.*