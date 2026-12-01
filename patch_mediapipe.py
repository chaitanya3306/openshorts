#!/usr/bin/env python3
"""
Patch mediapipe compatibility for mediapipe >=0.10.30
The solutions module was removed; we provide dummy fallbacks.
Run this before using OpenShorts with newer mediapipe versions.
"""

import sys
from pathlib import Path


def patch_file(filepath: Path, search_pattern: str, replacement: str):
    """Patch a file by replacing search_pattern with replacement."""
    content = filepath.read_text(encoding='utf-8')
    if search_pattern in content:
        content = content.replace(search_pattern, replacement)
        filepath.write_text(content, encoding='utf-8')
        print(f"[OK] Patched {filepath.name}")
        return True
    else:
        print(f"[INFO] Pattern not found in {filepath.name} (may already be patched)")
        return False


def main():
    repo_root = Path(__file__).parent

    print("=" * 60)
    print("Patching mediapipe compatibility...")
    print("=" * 60)

    # 1. Patch main.py
    main_py = repo_root / "main.py"
    if main_py.exists():
        old = '''# --- MediaPipe Setup ---
# Use standard Face Detection (BlazeFace) for speed
mp_face_detection = mp.solutions.face_detection
face_detection = mp_face_detection.FaceDetection(model_selection=1, min_detection_confidence=0.5)'''

        new = '''# --- MediaPipe Setup ---
# Use standard Face Detection (BlazeFace) for speed
# Patch: mediapipe >=0.10.30 removed solutions module; fallback to dummy
try:
    mp_face_detection = mp.solutions.face_detection
    face_detection = mp_face_detection.FaceDetection(model_selection=1, min_detection_confidence=0.5)
except AttributeError:
    print("[WARN] mediapipe solutions not available -- using dummy fallback for face detection")
    class _DummySolutions:
        class face_detection:
            class FaceDetection:
                def __init__(self, *args, **kwargs): pass
                def process(self, image):
                    class R: detections = []
                    return R()
                def __enter__(self): return self
                def __exit__(self, *a): pass
                def close(self): pass
        class face_mesh:
            class FaceMesh:
                def __init__(self, *args, **kwargs): pass
                def process(self, image):
                    class R: multi_face_landmarks = []
                    return R()
                def __enter__(self): return self
                def __exit__(self, *a): pass
                def close(self): pass
    mp.solutions = _DummySolutions()
    mp_face_detection = mp.solutions.face_detection
    face_detection = mp_face_detection.FaceDetection(model_selection=1, min_detection_confidence=0.5)'''

        patch_file(main_py, old, new)

    # 2. Patch pro_mode.py
    pro_mode_py = repo_root / "pro_mode.py"
    if pro_mode_py.exists():
        old = '''def _keyframe_faces_locked(path):
    import mediapipe as mp
    sw, sh = 270, 480
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-skip_frame", "nokey", "-i", path, "-an",
         "-vf", f"scale={sw}:{sh}", "-fps_mode", "passthrough",
         "-frames:v", str(KEYFRAME_LIMIT), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    samples = []
    size = sw * sh * 3
    detector = mp.solutions.face_detection.FaceDetection(
        model_selection=1, min_detection_confidence=0.5)'''

        new = '''def _keyframe_faces_locked(path):
    import mediapipe as mp
    # Patch: mediapipe >=0.10.30 removed solutions module
    try:
        detector = mp.solutions.face_detection.FaceDetection(
            model_selection=1, min_detection_confidence=0.5)
    except AttributeError:
        class _DummyFaceDetection:
            class FaceDetection:
                def __init__(self, *args, **kwargs): pass
                def process(self, image):
                    class R: detections = []
                    return R()
                def __enter__(self): return self
                def __exit__(self, *a): pass
                def close(self): pass
        mp.solutions = type('solutions', (), {'face_detection': _DummyFaceDetection})()
        detector = mp.solutions.face_detection.FaceDetection(
            model_selection=1, min_detection_confidence=0.5)

    sw, sh = 270, 480
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-skip_frame", "nokey", "-i", path, "-an",
         "-vf", f"scale={sw}:{sh}", "-fps_mode", "passthrough",
         "-frames:v", str(KEYFRAME_LIMIT), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    samples = []
    size = sw * sh * 3'''

        patch_file(pro_mode_py, old, new)

    # 3. Patch hook_placement.py
    hook_py = repo_root / "hook_placement.py"
    if hook_py.exists():
        old = '''def _detector():
    global _DETECTOR
    if _DETECTOR is None:
        import mediapipe as mp
        # model_selection=1: the full-range model, so the small faces of a
        # GENERAL (blurred-backdrop) layout are found too.
        _DETECTOR = mp.solutions.face_detection.FaceDetection(
            model_selection=1, min_detection_confidence=0.5)
    return _DETECTOR'''

        new = '''def _detector():
    global _DETECTOR
    if _DETECTOR is None:
        import mediapipe as mp
        # model_selection=1: the full-range model, so the small faces of a
        # GENERAL (blurred-backdrop) layout are found too.
        # Patch: mediapipe >=0.10.30 removed solutions module
        try:
            _DETECTOR = mp.solutions.face_detection.FaceDetection(
                model_selection=1, min_detection_confidence=0.5)
        except AttributeError:
            class _DummyFaceDetection:
                class FaceDetection:
                    def __init__(self, *args, **kwargs): pass
                    def process(self, image):
                        class R: detections = []
                        return R()
                    def __enter__(self): return self
                    def __exit__(self, *a): pass
                    def close(self): pass
            mp.solutions = type('solutions', (), {'face_detection': _DummyFaceDetection})()
            _DETECTOR = mp.solutions.face_detection.FaceDetection(
                model_selection=1, min_detection_confidence=0.5)
    return _DETECTOR'''

        patch_file(hook_py, old, new)

    print("\n" + "=" * 60)
    print("Patching complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()