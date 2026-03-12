"""
face_scripts/face_recognizer.py
=================================
Real-time face detection + recognition using:
  • OpenCV Haarcascade  – face detection
  • KNN classifier      – identity recognition (trained by face_trainer.py)

Called from attendance/views.py :: api_recognize_frame()
"""

import os
import cv2
import json
import pickle
import numpy as np

# ─── Constants ────────────────────────────────────────────────────────────────

# Path to OpenCV's bundled frontal-face Haarcascade XML
CASCADE_PATH = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"

# Euclidean-distance threshold for KNN:
# If the nearest-neighbour distance > THRESHOLD we call it "Unknown".
# Tune this value based on your lighting / camera conditions.
# Lower  → stricter (fewer false positives, more unknowns)
# Higher → looser   (more matches, possible false positives)
DISTANCE_THRESHOLD = 8000.0

# Minimum face size in pixels – ignore tiny detections
MIN_FACE_SIZE = (80, 80)


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _load_model(trainer_dir: str):
    """
    Load the KNN classifier and label map from disk.
    Returns (clf, label_map) or (None, {}) if no model exists.
    """
    model_path     = os.path.join(trainer_dir, "trainer.pkl")
    label_map_path = os.path.join(trainer_dir, "labels.json")

    if not os.path.exists(model_path):
        return None, {}

    with open(model_path, "rb") as f:
        clf = pickle.load(f)

    label_map = {}
    if os.path.exists(label_map_path):
        with open(label_map_path, "r") as f:
            label_map = json.load(f)

    return clf, label_map


def _extract_feature(gray_face: np.ndarray) -> np.ndarray:
    """
    Must match the feature extraction used in face_trainer.py exactly.
    resize(100×100) → equaliseHist → flatten → float32
    """
    resized   = cv2.resize(gray_face, (100, 100))
    equalized = cv2.equalizeHist(resized)
    return equalized.flatten().astype(np.float32)


def _distance_to_confidence(distance: float, threshold: float) -> float:
    """
    Convert a KNN Euclidean distance to a 0-100 confidence percentage.
    distance=0        → 100 %  (perfect match)
    distance=threshold → 0 %   (at the boundary)
    distance>threshold → negative (clamped to 0)
    """
    if distance >= threshold:
        return 0.0
    return round((1.0 - distance / threshold) * 100.0, 1)


# ─── Public API ───────────────────────────────────────────────────────────────

def recognize_frame(frame: np.ndarray, trainer_dir: str, students: dict) -> list:
    """
    Detect and recognise all faces in a single BGR video frame.

    Args:
        frame       : BGR numpy array (from cv2.VideoCapture or webcam)
        trainer_dir : absolute path to media/trainer/
        students    : dict { student_id: name }  (passed from view)

    Returns:
        List of dicts – one per detected face:
        {
            "x", "y", "w", "h"   : bounding box (int)
            "student_id"         : str  ("Unknown" if unrecognised)
            "name"               : str
            "confidence_pct"     : float  (0-100)
            "confident"          : bool   (True if above threshold)
        }
    """
    clf, label_map = _load_model(trainer_dir)

    if clf is None:
        return []   # model not trained yet – nothing to do

    # ── Face detection ─────────────────────────────────────────────────────
    gray    = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    cascade = cv2.CascadeClassifier(CASCADE_PATH)

    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.2,
        minNeighbors=5,
        minSize=MIN_FACE_SIZE,
    )

    results = []

    for (x, y, w, h) in faces:
        face_crop = gray[y:y+h, x:x+w]
        feature   = _extract_feature(face_crop).reshape(1, -1)

        # ── KNN prediction + distance ──────────────────────────────────
        distances, _ = clf.kneighbors(feature, n_neighbors=1)
        distance     = float(distances[0][0])

        predicted_id = clf.predict(feature)[0]   # str  student_id

        confidence_pct = _distance_to_confidence(distance, DISTANCE_THRESHOLD)
        confident      = distance < DISTANCE_THRESHOLD

        if confident:
            student_id = predicted_id
            name       = label_map.get(student_id, students.get(student_id, "Unknown"))
        else:
            student_id = "Unknown"
            name       = "Unknown"

        results.append({
            "x":              int(x),
            "y":              int(y),
            "w":              int(w),
            "h":              int(h),
            "student_id":     student_id,
            "name":           name,
            "confidence_pct": confidence_pct,
            "confident":      confident,
        })

    return results
