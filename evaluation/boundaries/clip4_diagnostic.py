#!/usr/bin/env python3
"""
Clip 4 end diagnostic (read-only):
- Print words and gaps from 8s before to 20s after 376.44s
- Run ffmpeg silencedetect over that window
- Report real pauses vs transcript gaps
- Sensitivity: BOUNDARY_MIN_GAP = 0.25, 0.3, 0.4
"""
import json
import subprocess


def load_words(metadata_path):
    with open(metadata_path) as f:
        data = json.load(f)
    words = []
    for seg in data["transcript"]["segments"]:
        for w in seg.get("words", []):
            words.append({"w": w["word"], "s": w["start"], "e": w["end"]})
    return words


def main():
    metadata_path = r"C:\openshorts_benchmark\runs\baseline_v1\01\01_metadata.json"
    words = load_words(metadata_path)

    center = 376.44
    window_start = center - 8.0
    window_end = center + 20.0

    print(f"=== WORDS AND GAPS FROM {window_start:.2f}s TO {window_end:.2f}s ===")
    print(f"{'Idx':>4}  {'Word':<20}  {'Start':>8}  {'End':>8}  {'GapBefore':>9}  {'GapAfter':>9}")
    print("-" * 70)

    for i, w in enumerate(words):
        if window_start <= w["s"] <= window_end:
            gap_before = w["s"] - words[i-1]["e"] if i > 0 else 0
            gap_after = words[i+1]["s"] - w["e"] if i + 1 < len(words) else 0
            marker = " <-- CLIP END" if abs(w["e"] - center) < 0.1 else ""
            print(f"{i:>4}  {w['w'].strip():<20}  {w['s']:>8.2f}  {w['e']:>8.2f}  {gap_before:>9.3f}  {gap_after:>9.3f}{marker}")

    # Also show words just before window_start
    print("\n--- Words just before window ---")
    for i, w in enumerate(words):
        if window_start - 2.0 <= w["s"] < window_start:
            gap_before = w["s"] - words[i-1]["e"] if i > 0 else 0
            gap_after = words[i+1]["s"] - w["e"] if i + 1 < len(words) else 0
            print(f"{i:>4}  {w['w'].strip():<20}  {w['s']:>8.2f}  {w['e']:>8.2f}  {gap_before:>9.3f}  {gap_after:>9.3f}")

    # ffmpeg silencedetect
    print("\n=== FFMPEG SILENCEDETECT (-35dB, 0.2s) ===")
    video_path = r"C:\openshorts_benchmark\videos_h264\01.mp4"
    cmd = [
        "ffmpeg", "-y",
        "-ss", str(window_start),
        "-t", str(window_end - window_start),
        "-i", video_path,
        "-af", "silencedetect=noise=-35dB:d=0.2",
        "-f", "null", "-"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    # Parse silencedetect output from stderr
    for line in result.stderr.split('\n'):
        if 'silence_start' in line or 'silence_end' in line or 'silence_duration' in line:
            print(line.strip())

    # Sensitivity analysis
    print("\n=== SENSITIVITY: BOUNDARIES IN RANGE AT DIFFERENT MIN_GAP ===")
    for min_gap in [0.25, 0.3, 0.4]:
        # Find sentence boundaries per find_sentence_boundaries logic
        sentence_ends = []
        sentence_starts = []
        for i, w in enumerate(words):
            word_text = w.get("w", "")
            start = float(w.get("s", 0))
            end = float(w.get("e", 0))

            # Sentence end: word ends with .?! AND (gap >= min_gap OR next capitalized)
            if word_text.strip().endswith(('.', '?', '!')):
                if i + 1 < len(words):
                    next_word = words[i + 1]
                    next_start = float(next_word.get("s", 0))
                    gap = next_start - end
                    next_text = next_word.get("w", "").strip()
                    if gap >= min_gap or (next_text and next_text[0].isupper()):
                        sentence_ends.append(end)
                else:
                    sentence_ends.append(end)

            # Sentence start: word capitalized AND (gap >= min_gap OR prev ends with .?!)
            if word_text.strip() and word_text.strip()[0].isupper():
                if i == 0:
                    sentence_starts.append(start)
                else:
                    prev_word = words[i - 1]
                    prev_end = float(prev_word.get("e", 0))
                    gap = start - prev_end
                    prev_text = prev_word.get("w", "").strip()
                    if gap >= min_gap or prev_text.endswith(('.', '?', '!')):
                        sentence_starts.append(start)

        # Pause boundaries
        pause_ends = []
        pause_starts = []
        for i in range(len(words) - 1):
            w1, w2 = words[i], words[i + 1]
            gap = float(w2.get("s", 0)) - float(w1.get("e", 0))
            if gap >= min_gap:
                pause_ends.append(float(w1.get("e", 0)))
                pause_starts.append(float(w2.get("s", 0)))

        # Count boundaries within 8s of clip 4 end (376.44)
        clip_end = 376.44
        all_boundaries = sentence_ends + sentence_starts + pause_ends + pause_starts
        in_range = [b for b in all_boundaries if abs(b - clip_end) <= 8.0]
        print(f"  min_gap={min_gap}: {len(in_range)} boundaries within 8s of 376.44s")
        for b in sorted(in_range):
            print(f"    {b:.2f} (offset {b - clip_end:+.2f}s)")


if __name__ == "__main__":
    main()