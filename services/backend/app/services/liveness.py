from typing import List, Tuple

import numpy as np

from .motion import motion_score


def liveness_score(frames: List[np.ndarray]) -> Tuple[float, str]:
    if len(frames) < 2:
        return 0.4, "Insufficient frames"

    motion = motion_score(frames)
    if motion > 0.25:
        return float(np.clip(motion, 0.0, 1.0)), "Natural micro-motions detected"

    return 0.3, "Low motion variance"
