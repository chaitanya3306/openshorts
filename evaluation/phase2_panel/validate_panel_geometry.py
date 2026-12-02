#!/usr/bin/env python3
"""
Validate PANEL layout geometry mathematically.
"""
import math

# Output dimensions
OUT_W, OUT_H = 1080, 1920

# Source dimensions (typical 1080p landscape)
SRC_W, SRC_H = 1920, 1080

# Current PANEL settings
PANEL_TIGHTNESS = 0.85
VERTICAL_BIAS = 0.42
NEIGHBOUR_GAP_FACTOR = 0.9

def tile_grid(count):
    """Current implementation: always 2x2"""
    cols, rows = 2, 2
    tile_w = OUT_W // cols
    tile_h = OUT_H // rows
    return cols, rows, tile_w - (tile_w % 2), tile_h - (tile_h % 2)

def panel_geometry(centre, neighbour_gap=None, tightness=PANEL_TIGHTNESS):
    """Compute crop for one person"""
    cols, rows, tile_w, tile_h = tile_grid(3)  # 3 or 4 people same grid
    aspect = tile_w / float(tile_h)  # 540/960 = 0.5625

    crop_h = int(round(SRC_H * max(0.3, min(tightness, 1.0))))
    crop_w = int(round(crop_h * aspect))
    if crop_w > SRC_W:
        crop_w = SRC_W
        crop_h = int(round(crop_w / aspect))

    if neighbour_gap:
        allowed = max(int(neighbour_gap * NEIGHBOUR_GAP_FACTOR), 2)
        if crop_w > allowed:
            crop_w = allowed
            crop_h = int(round(crop_w / aspect))
    crop_w -= crop_w % 2
    crop_h -= crop_h % 2

    cx, cy = centre[0], centre[1]
    x = max(0, min(int(round(cx - crop_w / 2.0)), SRC_W - crop_w))
    y = max(0, min(int(round(cy - crop_h * VERTICAL_BIAS)), SRC_H - crop_h))
    return crop_w, crop_h, x, y, tile_w, tile_h

def neighbour_gaps(centres):
    xs = [c[0] for c in centres]
    gaps = []
    for i, x in enumerate(xs):
        others = [abs(x - o) for j, o in enumerate(xs) if j != i]
        gaps.append(min(others) if others else None)
    return gaps

# Test scenarios
print("=" * 60)
print("PANEL GEOMETRY VALIDATION")
print("=" * 60)
print(f"Output: {OUT_W}x{OUT_H}")
print(f"Source: {SRC_W}x{SRC_H}")
print(f"PANEL_TIGHTNESS: {PANEL_TIGHTNESS}")
print(f"VERTICAL_BIAS: {VERTICAL_BIAS}")
print()

# Tile grid
cols, rows, tile_w, tile_h = tile_grid(3)
print(f"Tile grid: {cols}x{rows} = {tile_w}x{tile_h} per tile")
print(f"Tile aspect: {tile_w/tile_h:.4f} (9:16 = {9/16:.4f})")
print(f"Tile height as % of output: {tile_h/OUT_H*100:.1f}%")
print()

# Scenario 1: 3 people evenly spaced across 1920px
print("-" * 60)
print("SCENARIO 1: 3 people evenly spaced (centres at 320, 960, 1600)")
centres_3 = [(320, 540), (960, 540), (1600, 540)]
gaps = neighbour_gaps(centres_3)
print(f"Gaps between centres: {gaps}")

for i, centre in enumerate(centres_3):
    cw, ch, cx, cy, tw, th = panel_geometry(centre, neighbour_gap=gaps[i])
    print(f"  Person {i}: crop={cw}x{ch} at ({cx},{cy}) -> tile={tw}x{th}")
    print(f"    Crop as % of source: {cw/SRC_W*100:.1f}% x {ch/SRC_H*100:.1f}%")
    print(f"    Subject height in tile: {ch/th*100:.1f}% (after scaling)")
    print(f"    Subject height in FULL output: {th/OUT_H*100:.1f}% (max possible)")

# Scenario 2: 4 people evenly spaced
print("-" * 60)
print("SCENARIO 2: 4 people evenly spaced (centres at 240, 720, 1200, 1680)")
centres_4 = [(240, 540), (720, 540), (1200, 540), (1680, 540)]
gaps = neighbour_gaps(centres_4)
print(f"Gaps between centres: {gaps}")

for i, centre in enumerate(centres_4):
    cw, ch, cx, cy, tw, th = panel_geometry(centre, neighbour_gap=gaps[i])
    print(f"  Person {i}: crop={cw}x{ch} at ({cx},{cy}) -> tile={tw}x{th}")
    print(f"    Crop as % of source: {cw/SRC_W*100:.1f}% x {ch/SRC_H*100:.1f}%")
    print(f"    Subject height in tile: {ch/th*100:.1f}% (after scaling)")
    print(f"    Subject height in FULL output: {th/OUT_H*100:.1f}% (max possible)")

# Scenario 3: 3 people with tighter spacing (realistic podcast)
print("-" * 60)
print("SCENARIO 3: 3 people tighter (centres at 480, 960, 1440)")
centres_3_tight = [(480, 540), (960, 540), (1440, 540)]
gaps = neighbour_gaps(centres_3_tight)
print(f"Gaps between centres: {gaps}")

for i, centre in enumerate(centres_3_tight):
    cw, ch, cx, cy, tw, th = panel_geometry(centre, neighbour_gap=gaps[i])
    print(f"  Person {i}: crop={cw}x{ch} at ({cx},{cy}) -> tile={tw}x{th}")
    print(f"    Crop as % of source: {cw/SRC_W*100:.1f}% x {ch/SRC_H*100:.1f}%")
    print(f"    Subject height in tile: {ch/th*100:.1f}% (after scaling)")

# What if we increase PANEL_TIGHTNESS to 1.0?
print("-" * 60)
print("SCENARIO 4: 3 people, PANEL_TIGHTNESS=1.0")
for i, centre in enumerate(centres_3):
    cw, ch, cx, cy, tw, th = panel_geometry(centre, neighbour_gap=gaps[i], tightness=1.0)
    print(f"  Person {i}: crop={cw}x{ch} at ({cx},{cy}) -> tile={tw}x{th}")
    print(f"    Crop as % of source: {cw/SRC_W*100:.1f}% x {ch/SRC_H*100:.1f}%")
    print(f"    Subject height in tile: {ch/th*100:.1f}% (after scaling)")

# What if we use 1x3 grid for 3 people?
print("-" * 60)
print("SCENARIO 5: 1x3 grid for 3 people (hypothetical)")
tile_w_1x3 = OUT_W  # 1080
tile_h_1x3 = OUT_H // 3  # 640
aspect_1x3 = tile_w_1x3 / tile_h_1x3  # 1.6875 (landscape)
print(f"Tile: {tile_w_1x3}x{tile_h_1x3}, aspect={aspect_1x3:.4f} (landscape)")
print(f"Tile height as % of output: {tile_h_1x3/OUT_H*100:.1f}%")

# To fill a landscape tile from portrait source, we need wide crop
# Portrait crop from source matching tile aspect: crop_h = SRC_H = 1080, crop_w = 1080 * 1.6875 = 1822
# But neighbour gap limits this
for i, centre in enumerate(centres_3):
    gap = gaps[i] if i < len(gaps) else 640
    allowed = max(int(gap * NEIGHBOUR_GAP_FACTOR), 2)
    crop_w = min(1822, allowed)
    crop_h = int(crop_w / aspect_1x3)
    print(f"  Person {i}: crop={crop_w}x{crop_h} -> scaled to {tile_w_1x3}x{tile_h_1x3}")
    print(f"    Subject height in tile: {crop_h/tile_h_1x3*100:.1f}% (source crop fills {crop_h/SRC_H*100:.1f}% of source height)")
    print(f"    Subject height in FULL output: {tile_h_1x3/OUT_H*100:.1f}% (max possible)")

# Current evaluation metric issue
print("-" * 60)
print("EVALUATION METRIC ANALYSIS")
print("-" * 60)
print("subject_height metric measures largest YOLO person on FULL output frame")
print(f"Full output height: {OUT_H}px")
print(f"PANEL tile height: {tile_h}px = {tile_h/OUT_H*100:.1f}% of frame")
print(f"Max subject height in PANEL: {tile_h}px = {tile_h/OUT_H*100:.1f}% (if person fills tile)")
print(f"Ideal range per metric: 60-80% = {OUT_H*0.6:.0f}-{OUT_H*0.8:.0f}px")
print(f"PANEL max possible: {tile_h}px = {tile_h/OUT_H*100:.1f}% < 60% minimum!")
print()
print("CONCLUSION: The subject_height metric is FUNDAMENTALLY INCOMPATIBLE with PANEL layout.")
print("It assumes single-subject TRACK layout where person can fill 60-80% of frame.")
print("In PANEL, each person is in a tile that's only 50% of frame height.")

# Proposed fix: Per-tile subject height metric
print("-" * 60)
print("PROPOSED: Per-tile subject height metric")
print("-" * 60)
print("For PANEL layouts, measure subject height relative to THEIR TILE:")
print(f"  Tile height: {tile_h}px")
print(f"  Ideal per-tile range: 60-80% of tile = {tile_h*0.6:.0f}-{tile_h*0.8:.0f}px")
print(f"  Current crop_h: ~{int(SRC_H*PANEL_TIGHTNESS)}px -> scaled to {tile_h}px")
print(f"  Subject fills ~{PANEL_TIGHTNESS*100:.0f}% of tile height (before vertical bias)")
print(f"  Vertical bias {VERTICAL_BIAS} keeps headroom, reduces visible body")
print()
print("With PANEL_TIGHTNESS=0.85 and VERTICAL_BIAS=0.42:")
print(f"  Crop height: {int(SRC_H*0.85)}px = {0.85*100:.0f}% of source")
print(f"  Visible body in crop: ~{(1-0.42)*100:.0f}% of crop height (lower portion)")
print(f"  -> Effective subject fill: ~{0.85 * (1-0.42) * 100:.0f}% of tile")

# What vertical bias gives 60% tile fill?
# We want: tightness * (1 - bias) >= 0.6
# 0.85 * (1 - bias) >= 0.6
# 1 - bias >= 0.706
# bias <= 0.294
print(f"\nTo achieve 60% tile fill with tightness=0.85: bias <= {1 - 0.6/0.85:.3f}")
print(f"To achieve 70% tile fill with tightness=0.85: bias <= {1 - 0.7/0.85:.3f}")
print(f"To achieve 60% tile fill with tightness=1.0: bias <= {1 - 0.6/1.0:.3f}")
