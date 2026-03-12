"""
face_scripts/face_trainer.py
==============================
Trains a KNN-based face recognition model.

Pipeline:
  1. Walk media/student_images/<student_id>/ for every registered student.
  2. Load each face image, apply histogram equalisation, flatten to a vector.
  3. Fit a KNeighborsClassifier on all vectors.
  4. Persist the classifier (trainer.pkl) and a label map (labels.json)
     to media/trainer/.

Called from attendance/views.py :: api_train_model()
"""

import os
import cv2
import json
import pickle
import numpy as np

# scikit-learn KNN classifier
from sklearn.neighbors import KNeighborsClassifier


# ─── Feature extraction ───────────────────────────────────────────────────────

def _extract_feature(gray_img: np.ndarray) -> np.ndarray:
    """
    Convert a grayscale face image to a flat feature vector.
    Steps: resize → histogram-equalise → flatten.
    The same function must be used both here and in the recogniser.
    """
    resized   = cv2.resize(gray_img, (100, 100))
    equalized = cv2.equalizeHist(resized)
    return equalized.flatten().astype(np.float32)


# ─── Data loader ──────────────────────────────────────────────────────────────

def _load_training_data(student_img_dir: str, students: dict):
    """
    Walk the student_images directory and load all saved face crops.

    Args:
        student_img_dir : absolute path to media/student_images/
        students        : dict  { student_id: name }

    Returns:
        features  (list[np.ndarray])  – one per image
        labels    (list[str])         – student_id for each image
        label_map (dict)              – { student_id: name }
    """
    features  = []
    labels    = []
    label_map = {}

    for student_id, name in students.items():
        student_dir = os.path.join(student_img_dir, student_id)
        if not os.path.isdir(student_dir):
            continue

        loaded = 0
        for filename in sorted(os.listdir(student_dir)):
            if not filename.lower().endswith((".jpg", ".jpeg", ".png")):
                continue

            img_path = os.path.join(student_dir, filename)
            gray     = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
            if gray is None:
                continue

            features.append(_extract_feature(gray))
            labels.append(student_id)
            loaded += 1

        if loaded > 0:
            label_map[student_id] = name

    return features, labels, label_map


# ─── Public API ───────────────────────────────────────────────────────────────

def train_model(student_img_dir: str, trainer_dir: str, students: dict) -> dict:
    """
    Run the full training pipeline and save the model to disk.

    Args:
        student_img_dir : absolute path to media/student_images/
        trainer_dir     : absolute path to media/trainer/
        students        : dict { student_id: name }

    Returns:
        dict {
            success       : bool,
            message       : str,
            trained_count : int   (number of unique students trained),
            image_count   : int   (total images used),
        }
    """
    features, labels, label_map = _load_training_data(student_img_dir, students)

    if not features:
        return {
            "success":       False,
            "message":       ("No training images found. "
                              "Please register students and capture face images first."),
            "trained_count": 0,
            "image_count":   0,
        }

    unique_students = set(labels)
    if len(unique_students) < 1:
        return {
            "success":       False,
            "message":       "At least one student with face images is required.",
            "trained_count": 0,
            "image_count":   len(features),
        }

    X = np.array(features)    # shape: (N, 10000)
    y = np.array(labels)      # shape: (N,)

    # KNN with k=1 performs well for small, well-labelled datasets.
    # Increase k if you have many samples per student.
    n_neighbors = min(3, len(features))
    clf = KNeighborsClassifier(
        n_neighbors=n_neighbors,
        metric="euclidean",
        weights="distance",
    )
    clf.fit(X, y)

    # ── Persist model ──────────────────────────────────────────────────────
    os.makedirs(trainer_dir, exist_ok=True)

    model_path = os.path.join(trainer_dir, "trainer.pkl")
    with open(model_path, "wb") as f:
        pickle.dump(clf, f)

    label_map_path = os.path.join(trainer_dir, "labels.json")
    with open(label_map_path, "w") as f:
        json.dump(label_map, f, indent=2)

    return {
        "success":       True,
        "message":       (f"Model trained successfully! "
                          f"{len(unique_students)} student(s), "
                          f"{len(features)} image(s) used."),
        "trained_count": len(unique_students),
        "image_count":   len(features),
    }
