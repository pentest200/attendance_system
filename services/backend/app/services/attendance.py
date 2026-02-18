from typing import Dict

WEIGHTS = {
    "identity": 0.30,
    "liveness": 0.20,
    "wifi": 0.15,
    "location": 0.10,
    "motion": 0.10,
    "activity": 0.10
}

BUFFER = 0.05
MISSING_SCORE = 0.4


def aggregate(scores: Dict[str, float], availability: Dict[str, bool]) -> float:
    total = 0.0
    for key, weight in WEIGHTS.items():
        if availability.get(key, False):
            total += scores.get(key, 0.0) * weight
        else:
            total += MISSING_SCORE * weight
    total += BUFFER
    return min(total, 1.0)
