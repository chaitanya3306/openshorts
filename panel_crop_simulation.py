#!/usr/bin/env python3
"""
Simulate PANEL crop positioning at different VERTICAL_BIAS values.
Uses actual YOLO person detections from demo frames.
"""

import cv2
import numpy as np
from ultralytics import YOLO

# Constants matching panel_layout.py
OUT_W, OUT_H = 1080, 1920
SRC_W, SRC_H = 1920, 1080
PANEL_TIGHTNESS = 0.85
NEIGHBOUR_GAP_FACTOR = 0.9

# PANEL grid is always 2x2
TILE_W = OUT_W // 2  # 540
TILE_H = OUT_H // 2  # 960
TILE_ASPECT = TILE_W / float(TILE_H)  # 0.5625


def tile_grid():
    return 2, 2, TILE_W, TILE_H


def neighbour_gaps(centres):
    xs = [c[0] for c in centres]
    gaps = []
    for i, x in enumerate(xs):
        others = [abs(x - o) for j, o in enumerate(xs) if j != i]
        gaps.append(min(others) if others else None)
    return gaps


def panel_geometry(centre, neighbour_gap=None, tightness=PANEL_TIGHTNESS, vertical_bias=0.42):
    """Mirror of panel_layout.py panel_geometry() with configurable vertical_bias"""
    cols, rows, tile_w, tile_h = tile_grid()
    aspect = tile_w / float(tile_h)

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
    y = max(0, min(int(round(cy - crop_h * vertical_bias)), SRC_H - crop_h))
    return crop_w, crop_h, x, y, tile_w, tile_h


def analyze_person_in_crop(person_box, crop_x, crop_y, crop_w, crop_h, tile_w, tile_h):
    """Measure how the person fits in the crop and tile"""
    px1, py1, px2, py2 = person_box
    pw = px2 - px1
    ph = py2 - py1
    pcx = (px1 + px2) / 2
    pcy = (py1 + py2) / 2

    # Crop window in source coordinates
    crop_left = crop_x
    crop_top = crop_y
    crop_right = crop_x + crop_w
    crop_bottom = crop_y + crop_h

    # Visible portion of person in crop
    visible_left = max(px1, crop_left)
    visible_top = max(py1, crop_top)
    visible_right = min(px2, crop_right)
    visible_bottom = min(py2, crop_bottom)

    visible_w = max(0, visible_right - visible_left)
    visible_h = max(0, visible_bottom - visible_top)

    # Headroom: distance from crop top to person top
    headroom = max(0, py1 - crop_top)

    # Body crop: distance from person bottom to crop bottom
    body_room = max(0, crop_bottom - py2)

    # Scale to tile
    scale_x = tile_w / crop_w
    scale_y = tile_h / crop_h

    visible_h_in_tile = visible_h * scale_y
    person_h_in_tile = ph * scale_y

    # Person fill of tile height
    person_fill_pct = (person_h_in_tile / tile_h) * 100
    visible_fill_pct = (visible_h_in_tile / tile_h) * 100

    # Is head cropped?
    head_cropped = py1 < crop_top
    # Is body cropped?
    body_cropped = py2 > crop_bottom

    return {
        'person_box': person_box,
        'person_center': (pcx, pcy),
        'person_h': ph,
        'person_h_pct_of_source': ph / SRC_H * 100,
        'crop_box': (crop_x, crop_y, crop_w, crop_h),
        'crop_top': crop_top,
        'crop_bottom': crop_bottom,
        'visible_top': visible_top,
        'visible_bottom': visible_bottom,
        'visible_h': visible_h,
        'headroom': headroom,
        'body_room': body_room,
        'head_cropped': head_cropped,
        'body_cropped': body_cropped,
        'scale_y': scale_y,
        'person_h_in_tile': person_h_in_tile,
        'visible_h_in_tile': visible_h_in_tile,
        'person_fill_pct': person_fill_pct,
        'visible_fill_pct': visible_fill_pct,
    }


def simulate_frame(frame_path, frame_name, bias_values=[0.42, 0.35, 0.30]):
    """Run full simulation for one frame"""
    frame = cv2.imread(frame_path)
    h, w = frame.shape[:2]

    # Detect persons
    model = YOLO('yolov8n.pt')
    results = model(frame, classes=[0], verbose=False)

    persons = []
    for box in results[0].boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        conf = float(box.conf[0])
        cx = (x1 + x2) // 2
        cy = (y1 + y2) // 2
        if conf > 0.5:  # Filter low confidence
            persons.append({
                'box': (x1, y1, x2, y2),
                'center': (cx, cy),
                'conf': conf,
                'w': x2 - x1,
                'h': y2 - y1
            })

    print(f"\n{'='*60}")
    print(f"{frame_name}: {len(persons)} persons detected")
    print(f"{'='*60}")

    # Filter for PANEL: 3-4 people well separated
    if len(persons) < 3:
        print(f"  Too few people for PANEL ({len(persons)} < 3)")
        return None

    # Sort by x-coordinate (left to right)
    persons.sort(key=lambda p: p['center'][0])

    # Take up to 4 people (PANEL max)
    panel_persons = persons[:4]
    centres = [p['center'] for p in panel_persons]
    gaps = neighbour_gaps(centres)

    print(f"  Centres: {centres}")
    print(f"  Gaps: {gaps}")

    results = {}

    for bias in bias_values:
        print(f"\n  --- VERTICAL_BIAS = {bias} ---")
        bias_results = []

        for i, person in enumerate(panel_persons):
            centre = centres[i]
            gap = gaps[i] if i < len(gaps) else None

            cw, ch, cx, cy, tw, th = panel_geometry(centre, neighbour_gap=gap, vertical_bias=bias)
            analysis = analyze_person_in_crop(person['box'], cx, cy, cw, ch, tw, th)
            analysis['person_idx'] = i
            analysis['bias'] = bias
            bias_results.append(analysis)

            print(f"    Person {i}: centre={centre}, gap={gap}")
            print(f"      Crop: {cw}x{ch} at ({cx},{cy})")
            print(f"      Crop window Y: [{cy}, {cy+ch}]")
            print(f"      Person box Y: [{person['box'][1]}, {person['box'][3]}] (h={person['h']})")
            print(f"      Headroom: {analysis['headroom']:.0f}px, Body room: {analysis['body_room']:.0f}px")
            print(f"      Head cropped: {analysis['head_cropped']}, Body cropped: {analysis['body_cropped']}")
            print(f"      Person fill of tile: {analysis['person_fill_pct']:.1f}%")
            print(f"      Visible fill of tile: {analysis['visible_fill_pct']:.1f}%")

        results[bias] = bias_results

    # Generate visual comparison
    create_comparison_image(frame, panel_persons, results, frame_name)

    return results


def create_comparison_image(source_frame, persons, results, frame_name):
    """Create side-by-side comparison of all bias settings"""
    h, w = source_frame.shape[:2]

    bias_values = sorted(results.keys())
    n_bias = len(bias_values)

    # Each panel: source frame with crop overlay + tile preview
    panel_w = 600
    panel_h = 800
    comparison = np.zeros((panel_h, panel_w * n_bias, 3), dtype=np.uint8)

    for bi, bias in enumerate(bias_values):
        bias_results = results[bias]
        x_offset = bi * panel_w

        # Draw source frame (scaled down)
        scale = min(panel_w / w, 400 / h)
        small_w = int(w * scale)
        small_h = int(h * scale)
        small_frame = cv2.resize(source_frame, (small_w, small_h))
        comparison[0:small_h, x_offset:x_offset+small_w] = small_frame

        # Draw crops for each person
        for analysis in bias_results:
            cx, cy, cw, ch = analysis['crop_box']
            # Scale to small frame
            scx = int(cx * scale)
            scy = int(cy * scale)
            scw = int(cw * scale)
            sch = int(ch * scale)

            color = (0, 255, 0) if not analysis['head_cropped'] and not analysis['body_cropped'] else (0, 165, 255)
            if analysis['head_cropped'] or analysis['body_cropped']:
                color = (0, 0, 255)
            cv2.rectangle(comparison, (x_offset + scx, scy),
                         (x_offset + scx + scw, scy + sch), color, 2)

            # Draw person box
            px1, py1, px2, py2 = analysis['person_box']
            spx1 = int(px1 * scale)
            spy1 = int(py1 * scale)
            spx2 = int(px2 * scale)
            spy2 = int(py2 * scale)
            cv2.rectangle(comparison, (x_offset + spx1, spy1), (x_offset + spx2, spy2), (255, 0, 0), 1)

        # Add summary labels at bottom
        tile_y_start = 420
        for i, analysis in enumerate(bias_results):
            col = i % 2
            row = i // 2
            tx = x_offset + 20 + col * 200
            ty = tile_y_start + row * 30

            # Label with key metrics
            label = f"P{i} fill:{analysis['visible_fill_pct']:.0f}% headroom:{analysis['headroom']:.0f}px body_room:{analysis['body_room']:.0f}px"
            if analysis['head_cropped']:
                label += " HEAD-CROPPED"
            if analysis['body_cropped']:
                label += " BODY-CROPPED"
            cv2.putText(comparison, label, (tx, ty),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255,255,255), 1)

        # Bias label
        cv2.putText(comparison, f"BIAS={bias}", (x_offset + 10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2)

    cv2.imwrite(f'panel_comparison_{frame_name}.jpg', comparison)
    print(f"  Saved comparison: panel_comparison_{frame_name}.jpg")


def main():
    frames = [
        ('demo_frame_25.jpg', 'frame_25'),
        ('demo_frame_50.jpg', 'frame_50'),
        ('demo_frame_75.jpg', 'frame_75'),
    ]

    all_results = {}

    for frame_path, frame_name in frames:
        all_results[frame_name] = simulate_frame(frame_path, frame_name)

    # Summary
    print("\n" + "="*60)
    print("SUMMARY: Average visible fill per bias")
    print("="*60)

    for bias in [0.42, 0.35, 0.30]:
        fills = []
        head_crops = 0
        body_crops = 0
        total = 0

        for frame_name, results in all_results.items():
            if results and bias in results:
                for analysis in results[bias]:
                    fills.append(analysis['visible_fill_pct'])
                    if analysis['head_cropped']:
                        head_crops += 1
                    if analysis['body_cropped']:
                        body_crops += 1
                    total += 1

        if fills:
            avg_fill = np.mean(fills)
            print(f"  Bias {bias}: avg visible fill = {avg_fill:.1f}%, head cropped: {head_crops}/{total}, body cropped: {body_crops}/{total}")

    return all_results


if __name__ == '__main__':
    main()