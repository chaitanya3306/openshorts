"""
Caption positioning evaluation against platform safe zones.
"""
from typing import Dict, Any, Optional, List
import logging
import re

logger = logging.getLogger(__name__)

# Platform safe zones for captions (bottom area to avoid)
CAPTION_SAFE_ZONE_BOTTOM = 0.20  # Bottom 20% reserved for platform UI
CAPTION_SAFE_ZONE_TOP = 0.10     # Top 10% avoid
CAPTION_SAFE_ZONE_SIDES = 0.05   # 5% each side

# ASS alignment codes: \an5 = center-bottom (for SPLIT seam)
SPLIT_ALIGNMENT = 5


def parse_ass_for_positions(ass_path: str) -> List[Dict]:
    """Parse ASS file to extract caption positions and timing."""
    events = []
    try:
        with open(ass_path, 'r', encoding='utf-8-sig') as f:
            content = f.read()

        in_events = False
        format_fields = None
        for line in content.split('\n'):
            line = line.strip()
            if line == "[Events]":
                in_events = True
                continue
            if in_events and line.startswith("Format:"):
                format_fields = [f.strip() for f in line[7:].split(',')]
                continue
            if in_events and line.startswith("Dialogue:") and format_fields:
                parts = line[9:].split(',', len(format_fields) - 1)
                event = dict(zip(format_fields, parts))

                # Parse style overrides in Text field
                text = event.get("Text", "")
                # Extract position overrides like {\pos(x,y)} or {\an5}
                pos_match = re.search(r'\\pos\(([\d.]+),([\d.]+)\)', text)
                an_match = re.search(r'\\an(\d)', text)

                event["ass_pos"] = (float(pos_match.group(1)), float(pos_match.group(2))) if pos_match else None
                event["ass_an"] = int(an_match.group(1)) if an_match else None
                events.append(event)
    except Exception as e:
        logger.warning(f"Failed to parse ASS for positions: {e}")
    return events


def evaluate_caption_position(subtitles_path: Optional[str], layout_ranges: Optional[Dict],
                              video_width: int = 1080, video_height: int = 1920) -> Dict[str, Any]:
    """
    Evaluate caption positioning against platform safe zones.

    For SPLIT layout: checks ASS {\an5} alignment on seam.

    Returns:
        Dict with: captions_present, in_safe_zone, split_alignment_correct,
                   warnings
    """
    result = {
        "captions_present": None,  # None = unavailable, True/False = evaluated
        "in_safe_zone": None,  # None = unavailable, True/False = evaluated
        "split_alignment_correct": None,
        "warnings": []
    }

    if not subtitles_path:
        result["warnings"].append("No subtitle file found")
        return result

    result["captions_present"] = True

    # Parse subtitles
    events = []
    if subtitles_path.endswith(".ass"):
        events = parse_ass_for_positions(subtitles_path)
    elif subtitles_path.endswith(".srt"):
        # SRT doesn't have positioning info
        result["warnings"].append("SRT subtitles have no positioning data; cannot verify safe zones")
        return result

    if not events:
        result["warnings"].append("No subtitle events parsed")
        return result

    result["in_safe_zone"] = True  # Default to safe, will be set to False if violations found

    # Check each caption event
    unsafe_count = 0
    split_events = 0
    split_correct = 0

    is_split_layout = False
    if layout_ranges:
        layouts = set(r.get("layout") for r in layout_ranges.get("ranges", []) if r.get("layout"))
        is_split_layout = "SPLIT" in layouts

    for event in events:
        text = event.get("Text", "").strip()
        if not text:
            continue

        # Check ASS position override
        if event.get("ass_pos"):
            x, y = event["ass_pos"]
            # Normalize to 0-1
            x_norm = x / video_width
            y_norm = y / video_height

            # Check safe zones
            if y_norm > 1 - CAPTION_SAFE_ZONE_BOTTOM:
                unsafe_count += 1
            if y_norm < CAPTION_SAFE_ZONE_TOP:
                unsafe_count += 1
            if x_norm < CAPTION_SAFE_ZONE_SIDES or x_norm > 1 - CAPTION_SAFE_ZONE_SIDES:
                unsafe_count += 1

        # Check SPLIT alignment (\an5)
        if is_split_layout and event.get("ass_an") is not None:
            split_events += 1
            if event["ass_an"] == SPLIT_ALIGNMENT:
                split_correct += 1

    if unsafe_count > 0:
        result["in_safe_zone"] = False
        result["warnings"].append(
            f"{unsafe_count} caption events outside safe zones "
            f"(bottom>{CAPTION_SAFE_ZONE_BOTTOM*100:.0f}%, top<{CAPTION_SAFE_ZONE_TOP*100:.0f}%, "
            f"sides<{CAPTION_SAFE_ZONE_SIDES*100:.0f}%)"
        )

    if is_split_layout and split_events > 0:
        result["split_alignment_correct"] = round(split_correct / split_events, 3)
        if result["split_alignment_correct"] < 1.0:
            result["warnings"].append(
                f"SPLIT layout: only {result['split_alignment_correct']*100:.0f}% "
                f"of captions use correct \\an5 alignment"
            )
    elif is_split_layout:
        result["warnings"].append("SPLIT layout detected but no ASS alignment data found")

    return result