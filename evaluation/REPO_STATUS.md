# Evaluation Directory — Repo Status Summary

**Date:** 2026-12-02  
**Phase 2 #1 Status:** Diagnostic complete, no implementation

---

## Directory Structure

```
evaluation/
├── baseline/           # Original baseline runs (pre-fix)
├── baseline_final/     # Current gold-standard baseline (5 clips, frozen)
├── baseline_fixed/     # Post-bug-fix re-runs
├── baseline_rerun/     # Re-runs for comparison
├── phase2_panel/       # Phase 2 #1 diagnostic artifacts
│   ├── PANEL_VERTICAL_FILL_DIAGNOSTIC_REPORT.md
│   ├── PANEL_CROP_POSITIONING_DIAGNOSTIC.md
│   ├── panel_crop_simulation.py
│   ├── validate_panel_geometry.py
│   ├── validate_panel_geometry_v2.py
│   ├── demo_frame_*.jpg (3 frames × 3 annotations)
│   └── panel_comparison_frame_*.jpg (2 comparisons)
└── REPO_STATUS.md      # This file
```

---

## Metrics in `evaluate_clips/metrics/` — What Each Measures Today

| Metric | File | Measures | Status |
|--------|------|----------|--------|
| **Resolution** | `resolution.py` | Output 1080×1920, aspect 9:16, no letterbox/pillarbox | ✅ Working |
| **Loudness** | `loudness.py` | Integrated LUFS (-14 target), true peak, LRA | ✅ Working |
| **Layout** | `layout.py` | Heuristic layout detection (PANEL/SPLIT/TRACK/GENERAL) from face counts | ⚠️ Heuristic only |
| **Face Visibility** | `face_visibility.py` | % frames with faces, avg/max faces per frame | ✅ Working |
| **Subject Height** | `subject_height.py` | Largest YOLO person bbox height / frame height (60–80% ideal) | ⚠️ **Broken for PANEL** |
| **Crop Stability** | `crop_stability.py` | Frame-to-frame crop jitter (px) — falls back to subject movement if no recipe | ⚠️ Needs recipe |
| **Hook Position** | `hook_position.py` | Hook bbox in safe zone, overlaps face/caption zone | ⚠️ Needs recipe |
| **Caption Position** | `caption_position.py` | Captions in safe zone, SPLIT alignment (ASS `\an5`) | ⚠️ Needs subtitles |
| **Mid-Sentence** | `mid_sentence.py` | Cut at word boundaries using transcript | ⚠️ Needs transcript |
| **Duration** | `duration.py` | Actual vs target duration match | ⚠️ Needs recipe |

---

## Metric Existence Checklist

| Metric Category | Exists? | Notes |
|-----------------|---------|-------|
| **Selection-quality metric** | ❌ No | No metric scores Gemini's clip choices (virality, completeness, narrative) |
| **Caption-sync metric** | ⚠️ Partial | `caption_position.py` checks safe zone & SPLIT alignment, not word-level sync |
| **Audio loudness metric** | ✅ Yes | `loudness.py` — EBU R128 compliant (integrated LUFS, true peak, LRA) |
| **Crop-jitter metric** | ⚠️ Partial | `crop_stability.py` — measures but falls back to subject movement without recipe |

---

## Phase 2 #1 — PANEL Vertical Bias

**Diagnostic complete.** Evidence collected on 2 real frames (4-person layouts only).

| Aspect | Finding |
|--------|---------|
| **Measured** | 8 people, YOLO detections, actual crop geometry, head/body crop rates, visible fill |
| **Theoretical** | 3-person behavior, neighbour-gap clamping as root cause, adaptive bias formula |
| **Result** | 0.42 optimal (72% fill, 25% any crop); 0.30 worse (67% fill, 75% head-crop) |
| **Action** | No default change. Env var `PANEL_VERTICAL_BIAS` justified for operator override. |

**Missing measurement for implementation:** 3-person PANEL frames from actual baseline videos with end-to-end re-renders at 0.42 vs 0.35 vs 0.30.

---

## Baseline Clips (5 clips in `baseline_final/`)

| Clip | Duration | Layout | People | Key Issue |
|------|----------|--------|--------|-----------|
| imported_video_clip_1 | 28.5s | PANEL | 3 | subject_height 36.5% (metric false positive) |
| imported_video_clip_2 | 26.3s | PANEL | 4 | subject_height 37.4% |
| imported_video_clip_3 | 26.4s | PANEL | 5 | subject_height 34.6% |
| imported_video_clip_4 | 30.4s | PANEL | 4 | subject_height 37.0% |
| imported_video_clip_5 | 28.2s | PANEL | 3 | subject_height 26.4% |

**All 5 are PANEL layout** — the subject_height metric is fundamentally incompatible (max possible 50% vs 60% minimum).

---

## Next Phase Gates

| Phase | Task | Gate |
|-------|------|------|
| 2 #2 | Audio-visual speaker tracking for TRACK | Requires MEASURED crop stability improvement on real clips |
| 2 #3 | Crop stability instrumentation | Requires recipe camera_path in baseline clips |
| 3 | Evaluation framework hardening | Requires selection-quality metric, caption-sync metric |

---

*Generated at Phase 2 #1 closeout. Do not modify `baseline_final/`.*