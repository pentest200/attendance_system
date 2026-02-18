from typing import List

import numpy as np

try:
    import cv2
except ImportError:  # pragma: no cover
    cv2 = None


def motion_score(frames: List[np.ndarray]) -> float:
    if cv2 is None or len(frames) < 2:
        return 0.5

    diffs = []
    for idx in range(1, len(frames)):
        prev_gray = cv2.cvtColor(frames[idx - 1], cv2.COLOR_BGR2GRAY)
        next_gray = cv2.cvtColor(frames[idx], cv2.COLOR_BGR2GRAY)
        delta = cv2.absdiff(prev_gray, next_gray)
        diffs.append(delta.mean())

    score = float(np.clip(np.mean(diffs) / 15.0, 0.0, 1.0))
    return score
