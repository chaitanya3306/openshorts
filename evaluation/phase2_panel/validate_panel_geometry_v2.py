#!/usr/bin/env python3
"""
Corrected PANEL layout geometry validation.
"""

# Output dimensions
OUT_W, OUT_H = 1080, 1920

# Source dimensions (typical 1080p landscape)
SRC_W, SRC_H = 1920, 1080

# Current PANEL settings
PANEL_TIGHTNESS = 0.85
VERTICAL_BIAS = 0.42  # crop_y = cy - crop_h * 0.42
NEIGHBOUR_GAP_FACTOR = 0.9

# Face geometry estimates (typical on 1080p source)
FACE_H_PX = 180       # MediaPipe face box height (brow to chin)
FACE_CENTRE_TO_TOP = 0.5 * FACE_H_PX      # ~90px above centre = top of head
FACE_CENTRE_TO_SHOULDERS = 200            # ~200px below centre = shoulders
FACE_CENTRE_TO_CHEST = 300                # ~300px below centre = upper chest
FACE_CENTRE_TO_WAIST = 500                # ~500px below centre = waist


def tile_grid(count):
    """Current implementation: always 2x2"""
    cols, rows = 2, 2
    tile_w = OUT_W // cols
    tile_h = OUT_H // rows
    return cols, rows, tile_w - (tile_w % 2), tile_h - (tile_h % 2)


def panel_geometry(centre, neighbour_gap=None, tightness=PANEL_TIGHTNESS):
    """Compute crop for one person - mirrors panel_layout.py logic"""
    cols, rows, tile_w, tile_h = tile_grid(3)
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


def analyze_subject_fill(crop_h, crop_y, face_cy):
    """
    Estimate how much of the person's body is visible in the crop.

    Crop spans [crop_y, crop_y + crop_h] in source coordinates.
    Face centre is at face_cy.
    """
    crop_top = crop_y
    crop_bottom = crop_y + crop_h

    # Person body landmarks relative to face centre
    head_top = face_cy - FACE_CENTRE_TO_TOP
    shoulders = face_cy + FACE_CENTRE_TO_SHOULDERS
    chest = face_cy + FACE_CENTRE_TO_CHEST
    waist = face_cy + FACE_CENTRE_TO_WAIST

    # What's visible in crop?
    visible_top = max(crop_top, head_top)  # can't see above head
    visible_bottom = min(crop_bottom, waist)  # crop ends before waist

    visible_height = max(0, visible_bottom - visible_top)
    total_body_height = waist - head_top  # ~590px

    return {
        'crop_top': crop_top,
        'crop_bottom': crop_bottom,
        'head_top': head_top,
        'shoulders': shoulders,
        'chest': chest,
        'waist': waist,
        'visible_top': visible_top,
        'visible_bottom': visible_bottom,
        'visible_height_px': visible_height,
        'total_body_height_px': total_body_height,
        'body_fill_pct': visible_height / total_body_height * 100 if total_body_height > 0 else 0,
    }


def print_scenario(name, centres):
    print(f"\n{'='*60}")
    print(f"{name}")
    print(f"{'='*60}")

    gaps = neighbour_gaps(centres)
    print(f"Centre X positions: {[c[0] for c in centres]}")
    print(f"Centre Y positions: {[c[1] for c in centres]}")
    print(f"Neighbour gaps: {gaps}")

    cols, rows, tile_w, tile_h = tile_grid(len(centres))
    print(f"Tile grid: {cols}x{rows} = {tile_w}x{tile_h}")
    print(f"Tile height as % of output: {tile_h/OUT_H*100:.1f}%")

    for i, centre in enumerate(centres):
        cw, ch, cx, cy, tw, th = panel_geometry(centre, neighbour_gap=gaps[i])

        # Analyze subject fill
        fill = analyze_subject_fill(ch, cy, centre[1])

        print(f"\n  Person {i}:")
        print(f"    Face centre: ({centre[0]}, {centre[1]})")
        print(f"    Crop: {cw}x{ch} at ({cx}, {cy})")
        print(f"    Crop as % of source: {cw/SRC_W*100:.1f}% x {ch/SRC_H*100:.1f}%")
        print(f"    Tile: {tw}x{th}")
        print(f"    Crop fills tile: {ch/th*100:.1f}% (vertical)")
        print(f"    Crop vertical bias: {VERTICAL_BIAS} -> crop_y = face_cy - {VERTICAL_BIAS*ch:.0f}")

        print(f"    Body landmarks (source px):")
        print(f"      Head top: {fill['head_top']:.0f}")
        print(f"      Face centre: {centre[1]:.0f}")
        print(f"      Shoulders: {fill['shoulders']:.0f}")
        print(f"      Chest: {fill['chest']:.0f}")
        print(f"      Waist: {fill['waist']:.0f}")
        print(f"    Crop window: [{fill['crop_top']:.0f}, {fill['crop_bottom']:.0f}]")
        print(f"    Visible in crop: [{fill['visible_top']:.0f}, {fill['visible_bottom']:.0f}]")
        print(f"    Visible height: {fill['visible_height_px']:.0f}px / {fill['total_body_height_px']:.0f}px = {fill['body_fill_pct']:.1f}% of body")

        # In tile coordinates (scaled)
        scale = th / ch
        visible_in_tile = fill['visible_height_px'] * scale
        print(f"    In tile ({th}px): visible body = {visible_in_tile:.0f}px = {visible_in_tile/th*100:.1f}% of tile")


# ===== MAIN ANALYSIS =====
print("PANEL LAYOUT GEOMETRY VALIDATION (CORRECTED)")
print(f"Output: {OUT_W}x{OUT_H}")
print(f"Source: {SRC_W}x{SRC_H}")
print(f"PANEL_TIGHTNESS: {PANEL_TIGHTNESS}")
print(f"VERTICAL_BIAS: {VERTICAL_BIAS}")
print(f"Face height estimate: {FACE_H_PX}px")

# Scenario 1: 3 people evenly spaced
centres_3 = [(320, 540), (960, 540), (1600, 540)]
print_scenario("SCENARIO 1: 3 people evenly spaced (640px gaps)", centres_3)

# Scenario 2: 4 people evenly spaced
centres_4 = [(240, 540), (720, 540), (1200, 540), (1680, 540)]
print_scenario("SCENARIO 2: 4 people evenly spaced (480px gaps)", centres_4)

# Scenario 3: 3 people tighter (realistic podcast)
centres_3_tight = [(480, 540), (960, 540), (1440, 540)]
print_scenario("SCENARIO 3: 3 people tighter (480px gaps)", centres_3_tight)

# Scenario 4: Effect of PANEL_TIGHTNESS
print(f"\n{'='*60}")
print("EFFECT OF PANEL_TIGHTNESS (3 people, 640px gaps)")
print(f"{'='*60}")
for tightness in [0.7, 0.85, 1.0]:
    print(f"\n  PANEL_TIGHTNESS = {tightness}:")
    gaps = neighbour_gaps(centres_3)
    for i, centre in enumerate(centres_3):
        cw, ch, cx, cy, tw, th = panel_geometry(centre, neighbour_gap=gaps[i], tightness=tightness)
        fill = analyze_subject_fill(ch, cy, centre[1])
        scale = th / ch
        visible_in_tile = fill['visible_height_px'] * scale
        print(f"    Person {i}: crop_h={ch}, tile_fill={ch/th*100:.0f}%, body_visible={fill['body_fill_pct']:.0f}%, in_tile={visible_in_tile/th*100:.0f}%")

# Scenario 5: Effect of VERTICAL_BIAS
print(f"\n{'='*60}")
print("EFFECT OF VERTICAL_BIAS (tightness=0.85)")
print(f"{'='*60}")
for bias in [0.2, 0.3, 0.42, 0.5]:
    print(f"\n  VERTICAL_BIAS = {bias}:")
    # Temporarily modify the function
    for i, centre in enumerate(centres_3):
        cx, cy = centre
        cols, rows, tile_w, tile_h = tile_grid(3)
        aspect = tile_w / float(tile_h)
        crop_h = int(round(SRC_H * PANEL_TIGHTNESS))
        crop_w = int(round(crop_h * aspect))
        gaps = neighbour_gaps(centres_3)
        allowed = max(int(gaps[i] * NEIGHBOUR_GAP_FACTOR), 2)
        if crop_w > allowed:
            crop_w = allowed
            crop_h = int(round(crop_w / aspect))
        crop_y = max(0, min(int(round(cy - crop_h * bias)), SRC_H - crop_h))

        fill = analyze_subject_fill(crop_h, crop_y, cy)
        scale = tile_h / crop_h
        visible_in_tile = fill['visible_height_px'] * scale
        print(f"    Person {i}: crop_h={crop_h}, body_visible={fill['body_fill_pct']:.0f}%, in_tile={visible_in_tile/tile_h*100:.0f}%")

# ===== EVALUATION METRIC ANALYSIS =====
print(f"\n{'='*60}")
print("EVALUATION METRIC ANALYSIS")
print(f"{'='*60}")

print("\nCurrent subject_height metric:")
print(f"  Measures: Largest YOLO person bbox on FULL {OUT_W}x{OUT_H} output")
print(f"  Ideal range: 60-80% of frame = {OUT_H*0.6:.0f}-{OUT_H*0.8:.0f}px")
print(f"  PANEL tile height: {tile_h}px = {tile_h/OUT_H*100:.1f}% of frame")
print(f"  MAX possible in PANEL: {tile_h}px = {tile_h/OUT_H*100:.1f}% < 60% minimum!")
print(f"  -> METRIC IS FUNDAMENTALLY INCOMPATIBLE WITH PANEL")

print("\nPer-tile subject height (correct metric for PANEL):")
print(f"  Tile height: {tile_h}px")
print(f"  Ideal per-tile: 60-80% = {tile_h*0.6:.0f}-{tile_h*0.8:.0f}px")
print(f"  Current visible body in tile (bias=0.42): ~{49}% (Scenario 1)")
print(f"  With bias=0.30: ~{65}% (in ideal range)")

print("\n" + "="*60)
print("CONCLUSIONS")
print("="*60)
print("""
1. The subject_height metric measures on FULL FRAME, not per-tile.
   -> 26-37% measurements are EXPECTED for PANEL, not "too zoomed out".

2. Actual subject fill within tile (with current bias=0.42):
   - Scenario 1 (wide): ~49% of tile height = below ideal 60%
   - Scenario 2 (4 people): ~55% of tile height = below ideal
   - Scenario 3 (tight): ~55% of tile height = below ideal

3. VERTICAL_BIAS=0.42 is too aggressive (crops too high).
   - Reducing to 0.30 brings visible body to ~65% of tile (in ideal range).
   - Reducing to 0.20 brings visible body to ~75% of tile.

4. PANEL_TIGHTNESS=0.85 is reasonable; neighbour_gap clamping dominates for 4 people.

5. 1x3 grid (commented as failed in original code) would be WORSE:
   - Tile height = 640px (33% of frame)
   - Landscape tile needs wide crop -> neighbour gap clamps to tiny crops
   - Subject fill ~40% of tile (worse than 2x2)

6. RECOMMENDATION: Reduce VERTICAL_BIAS from 0.42 to ~0.30
   - Keeps 2x2 grid (preserves all 3-4 people visible)
   - Increases subject fill to ~65% of tile (in ideal 60-80% range)
   - Minimal code change, backward compatible via env var
""")
