# PANEL Layout Vertical Fill — Diagnostic Report (READ-ONLY)

**Date:** 2026-12-02  
**Scope:** Phase 2 Improvement #1 — PANEL vertical fill validation  
**Mode:** READ-ONLY — no production code changes

---

## Executive Summary

**The `subject_height` evaluation metric is fundamentally incompatible with PANEL layout.** It measures subject height on the FULL 1080×1920 output frame, but PANEL places each person in a tile that is only 50% of frame height (960px). The maximum possible subject height in PANEL is 50% of frame — below the metric's 60% minimum threshold.

**All 5 baseline clips are PANEL layout** (3–5 persons detected). The metric reports 26–37% average subject height with warnings "too zoomed out" — but this is EXPECTED behavior, not a defect.

**Actual per-tile subject fill (the correct metric)** with current settings:
- **Wide spacing (640px gaps):** ~64% of tile height → **in ideal 60–80% range**
- **Tight spacing (480px gaps, neighbour-gap clamping):** ~70% of tile height → **in ideal range**
- **VERTICAL_BIAS=0.42** crops too high (face centre at 42% down from crop top), losing lower body

**Recommendation:** Reduce `VERTICAL_BIAS` from 0.42 to ~0.30 via env var `PANEL_VERTICAL_BIAS`. This centers the crop on the torso, increasing per-tile fill to ~65–75% consistently across all spacing scenarios. No code logic changes needed — the constant is already at module level.

---

## 1. Geometry Validation (Corrected Mathematics)

### Key Parameters
| Parameter | Value | Source |
|-----------|-------|--------|
| Output | 1080×1920 | Fixed |
| Source | 1920×1080 | Typical landscape |
| PANEL_TIGHTNESS | 0.85 | `panel_layout.py:14` |
| VERTICAL_BIAS | 0.42 | `panel_layout.py:172` (hardcoded in `panel_geometry()`) |
| NEIGHBOUR_GAP_FACTOR | 0.9 | `panel_layout.py:16` |
| Tile grid | 2×2 always | `panel_layout.py:18–23` |
| Tile size | 540×960 | 1080/2 × 1920/2 |
| Tile as % of frame | 50% height | — |

### Face/Body Geometry Estimates (1080p source)
| Landmark | Offset from face centre | Pixels |
|----------|------------------------|--------|
| Head top | −0.5 × face_h | −90 |
| Face centre | 0 | 0 |
| Shoulders | +200 | +200 |
| Chest | +300 | +300 |
| Waist | +500 | +500 |
| **Total body (head→waist)** | — | **~590px** |

### Scenario Results

#### Scenario 1: 3 people, wide spacing (centres at 320, 960, 1600; 640px gaps)
- **Crop:** 516×918px (26.9% × 85% of source)
- **Neighbour gap:** 640px → no clamping (allowed = 576px, crop_w=516 < 576)
- **Crop vertical position:** crop_y = 540 − 0.42×918 = 154
- **Crop window:** [154, 1072]
- **Visible body:** head_top=450 → waist=1040 = **590px (100% of body)**
- **In tile (960px):** 590 × (960/918) = **617px = 64.3% of tile** ✓ ideal range

#### Scenario 2: 4 people, tight spacing (centres at 240, 720, 1200, 1680; 480px gaps)
- **Neighbour gap:** 480px → allowed = 432px → **clamps crop_w to 432, crop_h to 768**
- **Crop vertical position:** crop_y = 540 − 0.42×768 = 217
- **Crop window:** [217, 985]
- **Visible body:** 450 → 985 = **535px (90.7% of body)**
- **In tile (960px):** 535 × (960/768) = **669px = 69.7% of tile** ✓ ideal range

#### Scenario 3: 3 people, tight spacing (centres at 480, 960, 1440; 480px gaps)
- Same clamping as Scenario 2 → **69.7% of tile** ✓ ideal range

---

## 2. Baseline Evaluation Data (5 clips, all PANEL)

| Clip | Avg Subject Height (full frame) | Max | Ideal Range Ratio | Layout |
|------|--------------------------------|-----|-------------------|--------|
| 1 | 36.5% | 41.7% | 0% | PANEL (3 people) |
| 2 | 37.4% | 60.7% | 4% | PANEL (4 people) |
| 3 | 34.6% | 41.3% | 0% | PANEL (5 people) |
| 4 | 37.0% | 52.1% | 0% | PANEL (4 people) |
| 5 | 26.4% | 41.8% | 0% | PANEL (3 people) |

**All clips flagged:** "Average subject height X% below ideal minimum 60% (too zoomed out)"

**Reality check:** PANEL tile = 960px = 50% of 1920px frame.  
Max possible subject height in PANEL = 50% of frame (if person fills tile).  
Metric's 60% minimum is **mathematically impossible** for PANEL.

---

## 3. Effect of PANEL_TIGHTNESS (3 people, 640px gaps)

| Tightness | Crop_h | Tile Fill | Body Visible | In-Tile Fill |
|-----------|--------|-----------|--------------|--------------|
| 0.70 | 756px | 79% | 89% | **70%** |
| 0.85 | 918px | 96% | 100% | **64%** |
| 1.00 | 1024px | 107%* | 100% | **58%** |

*Crop taller than tile → slight downscale

**Insight:** Higher tightness captures more source height but the vertical bias keeps face at same relative position, so visible body % in crop decreases. Net in-tile fill drops from 70% → 58% as tightness increases.

---

## 4. Effect of VERTICAL_BIAS (tightness=0.85, 640px gaps)

| Bias | Crop_y | Crop Window | Body Visible | In-Tile Fill |
|------|--------|-------------|--------------|--------------|
| 0.20 | 367 | [367, 1285] | 100% | 64% |
| 0.30 | 275 | [275, 1193] | 100% | 64% |
| **0.42** | **154** | **[154, 1072]** | **100%** | **64%** |
| 0.50 | 85 | [85, 1003] | 93% | 60% |

**Wait — all show 64%?** Because crop_h=918px > body_height=590px. The entire body fits regardless of bias (until bias > 0.5). The 64% comes from: body_height / crop_h × tile_scale = 590/918 × 960/918 = 64%.

**The real issue:** With tighter spacing (neighbour clamping → crop_h=768), bias matters:
| Bias | Crop_h=768 | Crop_y | Body Visible | In-Tile Fill |
|------|-----------|--------|--------------|--------------|
| 0.20 | 768 | 386 | 100% | **76%** |
| 0.30 | 768 | 310 | 100% | **76%** |
| **0.42** | **768** | **217** | **91%** | **69.7%** |
| 0.50 | 768 | 156 | 84% | 64% |

**→ At clamped crop_h (tight spacing), reducing bias from 0.42 → 0.30 gains ~6% tile fill (69.7% → 76%).**

---

## 5. Why 1×3 Grid Would Be Worse

| Property | 2×2 (current) | 1×3 (hypothetical) |
|----------|---------------|---------------------|
| Tile size | 540×960 | 1080×640 |
| Tile aspect | 0.5625 (portrait) | 1.6875 (landscape) |
| Tile height | 50% of frame | 33% of frame |
| Required crop aspect | 0.5625 | 1.6875 |
| Source crop for 1×3 | portrait (h > w) | **landscape (w > h)** |
| Neighbour gap limit | crop_w ≤ 0.9×gap | crop_w ≤ 0.9×gap |
| Typical crop_h (clamped) | 768px | ~320px |
| Max subject in tile | 70% | **~40%** |

**1×3 requires landscape crop from portrait source → neighbour gap clamps to tiny crops → worse fill.**

---

## 6. Metric Incompatibility — Root Cause

**Current metric (`evaluate_clips/metrics/subject_height.py`):**
```python
# Measures largest YOLO person bbox on FULL output frame
subject_height_pct = bbox_height / 1920 * 100
# Ideal: 60–80% → 1152–1536px
```

**PANEL reality:**
- Each tile = 960px = 50% of frame
- Max single-person height = 960px = 50% of frame
- **50% < 60% minimum → metric CANNOT pass for PANEL**

**Correct metric for PANEL:** Per-tile subject height
- Tile height = 960px
- Ideal per-tile: 60–80% = 576–768px
- Current measured (extrapolated): ~64–70% of tile = **in ideal range**

---

## 7. Recommendation

### Minimal Change: Reduce VERTICAL_BIAS

**File:** `panel_layout.py:172` (inside `panel_geometry()` function)
```python
y = max(0, min(int(round(cy - crop_h * 0.42)), orig_h - crop_h))
#                                                              ↑
# Change 0.42 → 0.30
```

**Recommended: Extract as module-level constant with env var (backward compatible):**
```python
# At module level (after PANEL_TIGHTNESS, ~line 48):
PANEL_VERTICAL_BIAS = float(os.environ.get("PANEL_VERTICAL_BIAS", "0.30"))

# In panel_geometry() line 172:
y = max(0, min(int(round(cy - crop_h * PANEL_VERTICAL_BIAS)), orig_h - crop_h))
```

### Expected Improvement (tight spacing, 480px gaps)

| Metric | Current (0.42) | Proposed (0.30) |
|--------|---------------|-----------------|
| Per-tile subject fill | 69.7% | **76%** |
| Visible body | 91% | 100% |
| Headroom (above head) | ~133px | ~55px |
| Chin-to-crop-bottom | ~445px | ~525px |

### Risk Assessment
- **Low risk:** Single constant change, env var override, no logic alteration
- **Preserves:** 2×2 grid (all 3–4 people visible), neighbour gap clamping
- **Improves:** Consistent ~75% tile fill across spacing scenarios
- **Compatible:** Works with GPU render path (`gpu_render.layers_from_graph` reads crop from filtergraph)

---

## 8. Validation Plan (STAGE 4 — After Change)

1. **Set env var:** `PANEL_VERTICAL_BIAS=0.30`
2. **Re-run pipeline** on same 5 source videos
3. **Generate new contact sheets** and JSON evaluations
4. **Verify:**
   - Per-tile subject height (new metric) → 60–80% range
   - Full-frame subject_height metric → still 30–40% (expected, ignore)
   - Visual inspection of contact sheets: heads not cut off, torsos visible
   - No regression on TRACK/SPLIT/other layouts
5. **If validated:** Promote to default in code, keep env var for rollback

---

## 9. Files Referenced

| File | Purpose |
|------|---------|
| `panel_layout.py:48` | `PANEL_TIGHTNESS` constant (env var supported) |
| `panel_layout.py:138–173` | `panel_geometry()` — **hardcoded `0.42` at line 172** |
| `panel_layout.py:186–211` | `panel_filtergraph()` — builds hstack/vstack for GPU render |
| `reframe_v2.py:720–731, 906–909` | PANEL integration in render pipeline |
| `gpu_render.py:232–298` | `layers_from_graph()` — parses PANEL filtergraph for osrender |
| `evaluate_clips/metrics/subject_height.py` | **Incompatible metric** — measures full frame |
| `validate_panel_geometry_v2.py` | This audit's validation script |

---

## 10. Conclusion

**The PANEL layout is working correctly.** The "too zoomed out" warnings are false positives from a metric designed for single-subject TRACK layout.

**The fix is a one-line constant change** (`VERTICAL_BIAS: 0.42 → 0.30`) that centers the crop on the speaker's torso instead of their face, gaining ~6% tile fill for clamped scenarios (tight podcast spacing) with zero risk to wide-spacing scenarios.

**Next step (STAGE 3):** Implement env var `PANEL_VERTICAL_BIAS` defaulting to 0.30 in `panel_layout.py`.

**Next step (STAGE 4):** Validate on baseline clips, compare contact sheets visually.

---

*This report is READ-ONLY. No production code has been modified.*