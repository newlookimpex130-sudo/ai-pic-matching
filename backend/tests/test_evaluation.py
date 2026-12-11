import pytest

from app.modules.recognition.evaluation import evaluate_matching


def test_matching_metrics_tp_fp_fn_tn_and_f1():
    result = evaluate_matching(
        [True, True, False, False, True, False],
        [True, False, True, False, True, False],
    )
    assert result.true_positives == 2
    assert result.false_negatives == 1
    assert result.false_positives == 1
    assert result.true_negatives == 2
    assert result.precision == pytest.approx(2 / 3)
    assert result.recall == pytest.approx(2 / 3)
    assert result.f1 == pytest.approx(2 / 3)
    assert result.accuracy == pytest.approx(4 / 6)
    assert result.sample_count == 6


def test_empty_zero_denominators_and_length_validation():
    result = evaluate_matching([], [])
    assert result.sample_count == 0
    assert result.precision == result.recall == result.f1 == result.accuracy == 0.0
    with pytest.raises(ValueError):
        evaluate_matching([True], [])
