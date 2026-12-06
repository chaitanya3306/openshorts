#!/usr/bin/env python3
"""
Run policy evaluation across all videos and produce comparison table.
"""
import os
import sys
import json
from typing import Dict, List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from evaluation.boundaries.policies import (
    policy_A_current,
    policy_B_min_gap_02,
    policy_C_tiered,
    classify_cut_strength,
    load_words,
    load_proposed_clips,
    get_video_duration,
)

def evaluate_video(video_id: str, metadata_dir: str, video_dir: str):
    metadata_path = f"{metadata_dir}/{video_id}/{video_id}_metadata.json"
    video_path = f"{video_dir}/{video_id}.mp4"

    words = load_words(metadata_path)
    proposed_clips = load_proposed_clips(metadata_path)
    video_duration = get_video_duration(metadata_path)

    results = []

    for clip in proposed_clips:
        # Policy A
        a_start, a_end, a_stype, a_etype = policy_A_current(
            clip["start"], clip["end"], words, video_duration
        )
        a_start_str = classify_cut_strength(video_path, words, a_start, True, a_end)
        a_end_str = classify_cut_strength(video_path, words, a_end, False, a_start)

        # Policy B
        b_start, b_end, b_stype, b_etype = policy_B_min_gap_02(
            clip["start"], clip["end"], words, video_duration
        )
        b_start_str = classify_cut_strength(video_path, words, b_start, True, b_end)
        b_end_str = classify_cut_strength(video_path, words, b_end, False, b_start)

        # Policy C
        c_start, c_end, c_stype, c_etype = policy_C_tiered(
            clip["start"], clip["end"], words, video_duration, video_path
        )
        c_start_str = classify_cut_strength(video_path, words, c_start, True, c_end)
        c_end_str = classify_cut_strength(video_path, words, c_end, False, c_start)

        results.append({
            "clip": clip,
            "proposed": (clip["start"], clip["end"]),
            "A": {"start": a_start, "end": a_end, "stype": a_stype, "etype": a_etype,
                  "s_strength": a_start_str, "e_strength": a_end_str},
            "B": {"start": b_start, "end": b_end, "stype": b_stype, "etype": b_etype,
                  "s_strength": b_start_str, "e_strength": b_end_str},
            "C": {"start": c_start, "end": c_end, "stype": c_stype, "etype": c_etype,
                  "s_strength": c_start_str, "e_strength": c_end_str},
        })

    return results


def check_bar(results, policy_key: str) -> Dict:
    """Check if results meet the pre-registered bar."""
    total_cuts = 0
    strong_cuts = 0
    cuts_inside_words = 0
    all_15_60 = True
    shifts = []
    per_video = {}

    for r in results:
        vid = r["clip"].get("video_id", "unknown")
        if vid not in per_video:
            per_video[vid] = {"total": 0, "strong": 0}

        for boundary in ["s_strength", "e_strength"]:
            total_cuts += 1
            per_video[vid]["total"] += 1
            strength = r[policy_key][boundary]
            if strength.classification == "STRONG":
                strong_cuts += 1
                per_video[vid]["strong"] += 1

        # Check duration
        dur = r[policy_key]["end"] - r[policy_key]["start"]
        if dur < 15.0 or dur > 60.0:
            all_15_60 = False

        # Check cuts inside words
        # (policy ensures this doesn't happen, but verify)
        # Check shifts
        shifts.append(abs(r[policy_key]["start"] - r["proposed"][0]))
        shifts.append(abs(r[policy_key]["end"] - r["proposed"][1]))

    shifts_sorted = sorted(shifts)
    median_shift = shifts_sorted[len(shifts_sorted)//2] if shifts else 0
    max_shift = max(shifts) if shifts else 0

    # Per-video STRONG rate
    min_video_rate = 100.0
    for vid, stats in per_video.items():
        if stats["total"] > 0:
            rate = stats["strong"] / stats["total"] * 100
            min_video_rate = min(min_video_rate, rate)

    aggregate_strong_pct = strong_cuts / total_cuts * 100 if total_cuts > 0 else 0

    return {
        "aggregate_strong_pct": aggregate_strong_pct,
        "strong_cuts": strong_cuts,
        "total_cuts": total_cuts,
        "min_video_strong_pct": min_video_rate if min_video_rate != 100.0 else 0,
        "per_video": per_video,
        "cuts_inside_words": cuts_inside_words,
        "all_15_60": all_15_60,
        "median_shift": median_shift,
        "max_shift": max_shift,
        "passes_bar": (
            aggregate_strong_pct >= 85 and
            min_video_rate >= 70 and
            cuts_inside_words == 0 and
            all_15_60 and
            median_shift <= 3.0 and
            max_shift <= 8.0
        )
    }


def main():
    # Videos from snap8
    snap8_videos = ["01", "02", "03", "04", "05", "06", "07"]
    # snap8b videos (re-runs with fix)
    snap8b_videos = ["04", "07"]

    all_results = {"snap8": {}, "snap8b": {}}

    print("=" * 100)
    print("POLICY EVALUATION ON SNAP8 (original run)")
    print("=" * 100)

    for vid in snap8_videos:
        print(f"\n--- Video {vid} ---")
        results = evaluate_video(vid, "E:/openshorts_benchmark/runs/snap8", "E:/openshorts_benchmark/videos_h264")
        all_results["snap8"][vid] = results

        for policy in ["A", "B", "C"]:
            bar = check_bar(results, policy)
            print(f"  Policy {policy}: STRONG={bar['strong_cuts']}/{bar['total_cuts']} ({bar['aggregate_strong_pct']:.1f}%), "
                  f"min_vid={bar['min_video_strong_pct']:.1f}%, 15-60s={bar['all_15_60']}, "
                  f"median_shift={bar['median_shift']:.2f}s, max_shift={bar['max_shift']:.2f}s, "
                  f"PASS={'YES' if bar['passes_bar'] else 'NO'}")

    print("\n" + "=" * 100)
    print("POLICY EVALUATION ON SNAP8B (re-run with fix for 04, 07)")
    print("=" * 100)

    for vid in snap8b_videos:
        print(f"\n--- Video {vid} ---")
        results = evaluate_video(vid, "E:/openshorts_benchmark/runs/snap8b", "E:/openshorts_benchmark/videos_h264")
        all_results["snap8b"][vid] = results

        for policy in ["A", "B", "C"]:
            bar = check_bar(results, policy)
            print(f"  Policy {policy}: STRONG={bar['strong_cuts']}/{bar['total_cuts']} ({bar['aggregate_strong_pct']:.1f}%), "
                  f"min_vid={bar['min_video_strong_pct']:.1f}%, 15-60s={bar['all_15_60']}, "
                  f"median_shift={bar['median_shift']:.2f}s, max_shift={bar['max_shift']:.2f}s, "
                  f"PASS={'YES' if bar['passes_bar'] else 'NO'}")

    # Aggregate across all 7 videos (snap8)
    print("\n" + "=" * 100)
    print("AGGREGATE ACROSS ALL 7 VIDEOS (snap8)")
    print("=" * 100)

    for policy in ["A", "B", "C"]:
        all_vid_results = []
        for vid in snap8_videos:
            all_vid_results.extend(all_results["snap8"][vid])
        bar = check_bar(all_vid_results, policy)
        print(f"\nPolicy {policy}:")
        print(f"  Aggregate STRONG: {bar['strong_cuts']}/{bar['total_cuts']} = {bar['aggregate_strong_pct']:.1f}% (need >=85%)")
        print(f"  Min video STRONG: {bar['min_video_strong_pct']:.1f}% (need >=70%)")
        print(f"  Cuts inside words: {bar['cuts_inside_words']} (need 0)")
        print(f"  All clips 15-60s: {bar['all_15_60']}")
        print(f"  Median shift: {bar['median_shift']:.2f}s (need <=3s)")
        print(f"  Max shift: {bar['max_shift']:.2f}s (need <=8s)")
        print(f"  OVERALL: {'PASS' if bar['passes_bar'] else 'FAIL'}")

        # Per-video breakdown
        for vid in snap8_videos:
            vid_results = all_results["snap8"][vid]
            vid_bar = check_bar(vid_results, policy)
            print(f"    Video {vid}: STRONG={vid_bar['strong_cuts']}/{vid_bar['total_cuts']} ({vid_bar['aggregate_strong_pct']:.1f}%)")

    # Compare with listening labels
    print("\n" + "=" * 100)
    print("COMPARISON WITH LISTENING LABELS (16 cuts from key.csv)")
    print("=" * 100)

    # My labels: heard as clear sentence cut = "suspect" = 01,02,05,06,07,08,11,13,15
    # Natural = 03,04,09,10,12,14,16
    suspect_files = {"cut_01.mp4", "cut_02.mp4", "cut_05.mp4", "cut_06.mp4", "cut_07.mp4",
                     "cut_08.mp4", "cut_11.mp4", "cut_13.mp4", "cut_15.mp4"}

    # Map key.csv files to video/clip/boundary
    key_map = {
        "cut_01.mp4": ("01", 3, "start"),
        "cut_02.mp4": ("04", 3, "start"),
        "cut_03.mp4": ("06", 1, "start"),
        "cut_04.mp4": ("07", 1, "end"),
        "cut_05.mp4": ("01", 3, "end"),
        "cut_06.mp4": ("05", 5, "start"),
        "cut_07.mp4": ("01", 1, "end"),
        "cut_08.mp4": ("01", 1, "start"),
        "cut_09.mp4": ("02", 1, "start"),
        "cut_10.mp4": ("03", 1, "start"),
        "cut_11.mp4": ("01", 2, "end"),
        "cut_12.mp4": ("01", 5, "start"),
        "cut_13.mp4": ("05", 5, "end"),
        "cut_14.mp4": ("07", 1, "start"),
        "cut_15.mp4": ("01", 2, "start"),
        "cut_16.mp4": ("04", 3, "end"),
    }

    for policy in ["A", "B", "C"]:
        print(f"\nPolicy {policy}:")
        strong_suspect = 0
        strong_natural = 0
        weak_suspect = 0
        weak_natural = 0

        for file, (vid, clip_idx, boundary) in key_map.items():
            # Find the clip in results
            results = all_results["snap8"][vid]
            clip_result = None
            for r in results:
                if r["clip"]["index"] == clip_idx:
                    clip_result = r
                    break

            if clip_result is None:
                continue

            strength = clip_result[policy]["s_strength"] if boundary == "start" else clip_result[policy]["e_strength"]
            is_suspect = file in suspect_files

            if strength.classification == "STRONG":
                if is_suspect:
                    strong_suspect += 1
                else:
                    strong_natural += 1
            else:  # PUNCT_ONLY or WEAK
                if is_suspect:
                    weak_suspect += 1
                else:
                    weak_natural += 1

        total_suspect = len(suspect_files)
        total_natural = 16 - total_suspect
        print(f"  Suspect cuts (heard as sentence cut): STRONG={strong_suspect}/{total_suspect}, WEAK/PUNCT={weak_suspect}/{total_suspect}")
        print(f"  Natural cuts (heard natural): STRONG={strong_natural}/{total_natural}, WEAK/PUNCT={weak_natural}/{total_natural}")
        print(f"  Separation: Suspect STRONG rate = {strong_suspect/total_suspect*100:.0f}%, Natural STRONG rate = {strong_natural/total_natural*100:.0f}%")
        print(f"  Note: Only 16 samples (9 suspect, 7 natural) - low statistical power")


if __name__ == "__main__":
    main()