"""
Contact sheet generation (6 representative frames per clip).
"""
import cv2
import numpy as np
from pathlib import Path
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)

# 6 representative frame positions (as fractions of duration)
# 1.0 is past the last frame; use 0.95 to get the last valid frame
FRAME_POSITIONS = [0.0, 0.2, 0.4, 0.6, 0.8, 0.95]
THUMBNAIL_WIDTH = 320
THUMBNAIL_HEIGHT = 568  # Maintains 9:16 aspect
PADDING = 10
LABEL_HEIGHT = 30


def generate_contact_sheet(video_path: str, output_path: str,
                           frame_positions: List[float] = None) -> bool:
    """
    Generate a contact sheet with 6 representative frames.

    Args:
        video_path: Path to input video
        output_path: Path to output JPEG
        frame_positions: List of fractional positions (0-1), default 6 positions

    Returns:
        True if successful
    """
    if frame_positions is None:
        frame_positions = FRAME_POSITIONS

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        logger.error(f"Could not open video: {video_path}")
        return False

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps if fps > 0 else 0

    frames = []
    labels = []

    for pos in frame_positions:
        timestamp = pos * duration
        frame_num = int(timestamp * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
        ret, frame = cap.read()
        if ret:
            # Resize to thumbnail size maintaining aspect
            h, w = frame.shape[:2]
            scale = min(THUMBNAIL_WIDTH / w, THUMBNAIL_HEIGHT / h)
            new_w = int(w * scale)
            new_h = int(h * scale)
            thumb = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)

            # Pad to exact thumbnail size (centered)
            canvas = np.zeros((THUMBNAIL_HEIGHT, THUMBNAIL_WIDTH, 3), dtype=np.uint8)
            y_offset = (THUMBNAIL_HEIGHT - new_h) // 2
            x_offset = (THUMBNAIL_WIDTH - new_w) // 2
            canvas[y_offset:y_offset+new_h, x_offset:x_offset+new_w] = thumb

            frames.append(canvas)
            labels.append(f"{pos*100:.0f}% ({timestamp:.1f}s)")
        else:
            # Black frame if read failed
            frames.append(np.zeros((THUMBNAIL_HEIGHT, THUMBNAIL_WIDTH, 3), dtype=np.uint8))
            labels.append(f"{pos*100:.0f}% (FAILED)")

    cap.release()

    if not frames:
        logger.error("No frames extracted")
        return False

    # Create contact sheet layout: 2 rows x 3 cols
    cols = 3
    rows = 2
    sheet_width = cols * THUMBNAIL_WIDTH + (cols + 1) * PADDING
    sheet_height = rows * (THUMBNAIL_HEIGHT + LABEL_HEIGHT) + (rows + 1) * PADDING

    contact_sheet = np.ones((sheet_height, sheet_width, 3), dtype=np.uint8) * 240  # Light gray background

    for idx, (frame, label) in enumerate(zip(frames, labels)):
        row = idx // cols
        col = idx % cols

        x = PADDING + col * (THUMBNAIL_WIDTH + PADDING)
        y = PADDING + row * (THUMBNAIL_HEIGHT + LABEL_HEIGHT + PADDING)

        # Place frame
        contact_sheet[y:y+THUMBNAIL_HEIGHT, x:x+THUMBNAIL_WIDTH] = frame

        # Add label below frame
        label_y = y + THUMBNAIL_HEIGHT + 5
        cv2.putText(contact_sheet, label, (x + 5, label_y + 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (50, 50, 50), 1, cv2.LINE_AA)

    # Add clip name at top
    clip_name = Path(video_path).stem
    cv2.putText(contact_sheet, clip_name, (PADDING, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (30, 30, 30), 2, cv2.LINE_AA)

    # Save
    try:
        import os
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
        cv2.imwrite(output_path, contact_sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
        logger.info(f"Contact sheet saved: {output_path}")
        return True
    except Exception as e:
        logger.error(f"Failed to save contact sheet: {e}")
        return False


def generate_contact_sheet_from_frames(frames: List, output_path: str,
                                       labels: List[str] = None) -> bool:
    """
    Generate contact sheet from pre-extracted frames.

    Args:
        frames: List of frames (numpy arrays)
        output_path: Output JPEG path
        labels: Optional labels for each frame
    """
    if not frames:
        return False

    if labels is None:
        labels = [f"Frame {i+1}" for i in range(len(frames))]

    # Resize all frames to thumbnail size
    thumbs = []
    for frame in frames[:6]:  # Max 6 frames
        h, w = frame.shape[:2]
        scale = min(THUMBNAIL_WIDTH / w, THUMBNAIL_HEIGHT / h)
        new_w = int(w * scale)
        new_h = int(h * scale)
        thumb = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)

        canvas = np.zeros((THUMBNAIL_HEIGHT, THUMBNAIL_WIDTH, 3), dtype=np.uint8)
        y_offset = (THUMBNAIL_HEIGHT - new_h) // 2
        x_offset = (THUMBNAIL_WIDTH - new_w) // 2
        canvas[y_offset:y_offset+new_h, x_offset:x_offset+new_w] = thumb
        thumbs.append(canvas)

    # Pad to 6 frames if fewer
    while len(thumbs) < 6:
        thumbs.append(np.zeros((THUMBNAIL_HEIGHT, THUMBNAIL_WIDTH, 3), dtype=np.uint8))
        labels.append("N/A")

    # Layout: 2x3
    cols = 3
    rows = 2
    sheet_width = cols * THUMBNAIL_WIDTH + (cols + 1) * PADDING
    sheet_height = rows * (THUMBNAIL_HEIGHT + LABEL_HEIGHT) + (rows + 1) * PADDING

    contact_sheet = np.ones((sheet_height, sheet_width, 3), dtype=np.uint8) * 240

    for idx, (frame, label) in enumerate(zip(thumbs, labels)):
        row = idx // cols
        col = idx % cols
        x = PADDING + col * (THUMBNAIL_WIDTH + PADDING)
        y = PADDING + row * (THUMBNAIL_HEIGHT + LABEL_HEIGHT + PADDING)

        contact_sheet[y:y+THUMBNAIL_HEIGHT, x:x+THUMBNAIL_WIDTH] = frame
        label_y = y + THUMBNAIL_HEIGHT + 5
        cv2.putText(contact_sheet, label, (x + 5, label_y + 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (50, 50, 50), 1, cv2.LINE_AA)

    try:
        cv2.imwrite(output_path, contact_sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
        return True
    except Exception as e:
        logger.error(f"Failed to save contact sheet: {e}")
        return False