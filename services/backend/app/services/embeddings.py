import base64
from typing import List, Optional, Tuple

import numpy as np

try:
    import cv2
except ImportError:  # pragma: no cover
    cv2 = None


EMBEDDING_WIDTH = 16
EMBEDDING_HEIGHT = 8


def decode_frame(data_url: str) -> Optional[np.ndarray]:
    if cv2 is None:
        return None

    if "," in data_url:
        data_url = data_url.split(",", 1)[1]
    raw = base64.b64decode(data_url)
    image = np.frombuffer(raw, dtype=np.uint8)
    return cv2.imdecode(image, cv2.IMREAD_COLOR)


def detect_face(frame: np.ndarray) -> Optional[np.ndarray]:
    if cv2 is None:
        return frame

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4)
    if len(faces) == 0:
        return None

    # Choose the largest face (closest to camera) when multiple faces are present.
    faces_sorted = sorted(faces, key=lambda box: box[2] * box[3], reverse=True)
    x, y, w, h = faces_sorted[0]

    # Reject tiny faces to avoid mismatches from background detections.
    frame_area = float(frame.shape[0] * frame.shape[1])
    face_area = float(w * h)
    if frame_area == 0 or (face_area / frame_area) < 0.05:
        return None

    # If another face is almost as large, treat it as ambiguous.
    if len(faces_sorted) > 1:
        second_area = float(faces_sorted[1][2] * faces_sorted[1][3])
        if second_area > 0 and (face_area / second_area) < 1.2:
            return None

    return frame[y : y + h, x : x + w]


def compute_embedding(frame: np.ndarray) -> List[float]:
    if cv2 is None:
        raise RuntimeError("OpenCV is required for embeddings")

    face = detect_face(frame)
    if face is None:
        raise ValueError("No single dominant face detected")
    gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, (EMBEDDING_WIDTH, EMBEDDING_HEIGHT))
    vector = resized.flatten().astype(np.float32)
    norm = np.linalg.norm(vector)
    if norm == 0:
        return vector.tolist()
    return (vector / norm).tolist()


def average_embeddings(vectors: List[List[float]]) -> List[float]:
    array = np.array(vectors, dtype=np.float32)
    mean = array.mean(axis=0)
    norm = np.linalg.norm(mean)
    if norm == 0:
        return mean.tolist()
    return (mean / norm).tolist()


def cosine_similarity(a: List[float], b: List[float]) -> float:
    vec_a = np.array(a, dtype=np.float32)
    vec_b = np.array(b, dtype=np.float32)
    norm = np.linalg.norm(vec_a) * np.linalg.norm(vec_b)
    if norm == 0:
        return 0.0
    return float(np.dot(vec_a, vec_b) / norm)


def parse_frames(frames: List[str]) -> Tuple[List[np.ndarray], List[str]]:
    decoded: List[np.ndarray] = []
    notes: List[str] = []
    for frame in frames:
        image = decode_frame(frame)
        if image is None:
            notes.append("Frame decode failed")
            continue
        decoded.append(image)
    return decoded, notes
