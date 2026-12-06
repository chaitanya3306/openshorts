#!/usr/bin/env python3
"""
Simulate the fixed boundary snap on proposed times from metadata.
This applies the FIXED clip_selection.py + boundary_snap.py to the proposed times.
"""
import os
import json
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Set boundary snap env vars to match the snap8 run
os.environ['BOUNDARY_SNAP_SECONDS'] = '8'
os.environ['BOUNDARY_LEAD_PAD'] = '0.10'
os.environ['BOUNDARY_TAIL_PAD'] = '0.25'
os.environ['BOUNDARY_MIN_GAP'] = '0.4'

# Also set clip duration bounds
os.environ['CLIP_MIN_SECONDS'] = '15'
os.environ['CLIP_MAX_SECONDS'] = '60'

from clip_selection import snap_clip_to_words
from boundary_snap import snap_clip_to_sentence_boundaries, get_boundary_params


def load_words(metadata_path):
    """Load full word list from metadata."""
    with open(metadata_path) as f:
        data = json.load(f)
    words = []
    for seg in data["transcript"]["segments"]:
        for w in seg.get("words", []):
            words.append({"w": w["word"], "s": w["start"], "e": w["end"]})
    return words


def load_proposed_clips(metadata_path):
    """Load proposed (Gemini) clips from metadata."""
    with open(metadata_path) as f:
        data = json.load(f)
    clips = []
    for clip_data in data["shorts"]:
        start, end = clip_data["proposed"]
        clips.append({
            "index": len(clips) + 1,
            "title": clip_data["video_title_for_youtube_short"],
            "start": start,
            "end": end,
        })
    clips.sort(key=lambda c: c["start"])
    return clips


def verify_clip(words, start, end, min_gap=0.4):
    """Verify a single clip's boundaries (same logic as verify_clip_boundaries.py)."""
    clip_words = [w for w in words if start <= w["s"] < end]
    if not clip_words:
        return {
            "start_ok": False, "end_ok": False,
            "cut_inside_word_start": False, "cut_inside_word_end": False,
        }

    first_idx = words.index(clip_words[0])
    last_idx = words.index(clip_words[-1])

    # start_ok
    start_ok = False
    if first_idx == 0:
        start_ok = True
    else:
        prev_word = words[first_idx - 1]
        curr_word = words[first_idx]
        gap = curr_word["s"] - prev_word["e"]
        prev_text = prev_word["w"].strip()
        if prev_text.endswith(".") or prev_text.endswith("?") or prev_text.endswith("!"):
            start_ok = True
        elif gap >= min_gap:
            start_ok = True

    # end_ok
    end_ok = False
    last_word = words[last_idx]
    last_text = last_word["w"].strip()
    if last_text.endswith(".") or last_text.endswith("?") or last_text.endswith("!"):
        end_ok = True
    elif last_idx + 1 < len(words):
        next_word = words[last_idx + 1]
        gap = next_word["s"] - last_word["e"]
        if gap >= min_gap:
            end_ok = True

    # cut_inside_word
    cut_inside_word_start = False
    cut_inside_word_end = False
    if 0 <= first_idx < len(words):
        w = words[first_idx]
        if w["s"] < start < w["e"]:
            cut_inside_word_start = True
    if 0 <= last_idx < len(words):
        w = words[last_idx]
        if w["s"] < end < w["e"]:
            cut_inside_word_end = True

    return {
        "start_ok": start_ok,
        "end_ok": end_ok,
        "cut_inside_word_start": cut_inside_word_start,
        "cut_inside_word_end": cut_inside_word_end,
    }


def simulate_video(video_id, metadata_dir):
    """Simulate fixed snap for one video."""
    metadata_path = os.path.join(metadata_dir, f"{video_id}", f"{video_id}_metadata.json")

    words = load_words(metadata_path)
    proposed_clips = load_proposed_clips(metadata_path)

    # Estimate video duration from last word
    video_duration = words[-1]["e"] if words else 600.0

    params = get_boundary_params()

    results = []
    for clip in proposed_clips:
        # Apply word snap
        ws, we = snap_clip_to_words(
            clip["start"], clip["end"], words, video_duration,
            15.0, 60.0
        )

        # Apply sentence snap
        snapped_start, snapped_end, stype, etype = snap_clip_to_sentence_boundaries(
            ws, we, words, video_duration, 15.0, 60.0,
            params["boundary_snap_seconds"], params["lead_pad"], params["tail_pad"], params["min_gap"]
        )

        # Verify
        v = verify_clip(words, snapped_start, snapped_end)
        v.update({
            "index": clip["index"],
            "title": clip["title"],
            "start": snapped_start,
            "end": snapped_end,
            "proposed_start": clip["start"],
            "proposed_end": clip["end"],
        })
        results.append(v)

    return results


def main():
    metadata_dir = "E:/openshorts_benchmark/runs/snap8"
    video_ids = ["01", "02", "03", "04", "05", "06", "07"]

    all_results = {}
    total_boundaries = 0
    total_ok = 0
    total_cut_inside_start = 0
    total_cut_inside_end = 0

    for vid in video_ids:
        results = simulate_video(vid, metadata_dir)
        all_results[vid] = results

        ok = sum(1 for r in results if r["start_ok"]) + sum(1 for r in results if r["end_ok"])
        total = len(results) * 2
        cut_s = sum(1 for r in results if r["cut_inside_word_start"])
        cut_e = sum(1 for r in results if r["cut_inside_word_end"])

        total_boundaries += total
        total_ok += ok
        total_cut_inside_start += cut_s
        total_cut_inside_end += cut_e

        print(f"Video {vid}: {ok}/{total} ({ok/total*100:.1f}%) boundaries OK, cuts inside: {cut_s}/{cut_e}")
        for r in results:
            print(f"  Clip {r['index']}: {r['start']:.3f}-{r['end']:.3f} (prop: {r['proposed_start']:.2f}-{r['proposed_end']:.2f}) S_OK={r['start_ok']} E_OK={r['end_ok']} CutS={r['cut_inside_word_start']} CutE={r['cut_inside_word_end']}")

    print(f"\n{'='*60}")
    print(f"AGGREGATE (SIMULATED): {total_ok}/{total_boundaries} = {total_ok/total_boundaries*100:.1f}%")
    print(f"Cuts inside word (start): {total_cut_inside_start}")
    print(f"Cuts inside word (end):   {total_cut_inside_end}")
    print(f"Total cuts inside words:  {total_cut_inside_start + total_cut_inside_end}")


if __name__ == "__main__":
    main()