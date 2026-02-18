from typing import Dict


def evaluate_activity(answer: str, correct: str) -> Dict[str, object]:
    answer = answer.strip().upper()
    correct = correct.strip().upper()
    return {
        "is_correct": answer == correct,
        "score": 1.0 if answer == correct else 0.0
    }
