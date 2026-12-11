"""Evaluation scaffolding; no accuracy is claimed without real labelled examples."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MatchingMetrics:
    true_positives: int
    false_positives: int
    false_negatives: int
    true_negatives: int
    precision: float
    recall: float
    f1: float
    accuracy: float
    sample_count: int


def evaluate_matching(expected: list[bool], predicted: list[bool]) -> MatchingMetrics:
    """Compare expected target presence with predicted match output."""
    if len(expected) != len(predicted):
        raise ValueError("expected and predicted must have equal length")
    tp = sum(1 for wanted, actual in zip(expected, predicted, strict=True) if wanted and actual)
    fp = sum(1 for wanted, actual in zip(expected, predicted, strict=True) if not wanted and actual)
    fn = sum(1 for wanted, actual in zip(expected, predicted, strict=True) if wanted and not actual)
    tn = sum(1 for wanted, actual in zip(expected, predicted, strict=True) if not wanted and not actual)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / len(expected) if expected else 0.0
    return MatchingMetrics(tp, fp, fn, tn, precision, recall, f1, accuracy, len(expected))
