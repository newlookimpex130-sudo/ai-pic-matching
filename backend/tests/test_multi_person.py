import numpy as np

from app.modules.recognition.multi_matching import compare_image_multi
from app.modules.recognition.provider import FaceBox, FaceProvider, ProviderInfo
from app.modules.recognition.service import compare_image


class SequenceProvider(FaceProvider):
    info = ProviderInfo("test", "1", False, "test")

    def __init__(self, vectors: list[np.ndarray]):
        self.vectors = vectors
        self.detect_calls = 0

    def detect(self, image_bgr: np.ndarray) -> list[FaceBox]:
        self.detect_calls += 1
        if image_bgr is None or not image_bgr.size:
            return []
        return [FaceBox(x=i * 10, y=0, w=1, h=1) for i in range(len(self.vectors))]

    def embed(self, image_bgr: np.ndarray, face: FaceBox) -> np.ndarray:
        return self.vectors[face.x // 10]


A = np.array([1.0, 0.0, 0.0], dtype=np.float32)
B = np.array([0.0, 1.0, 0.0], dtype=np.float32)
C = np.array([0.0, 0.0, 1.0], dtype=np.float32)
IMAGE = np.zeros((10, 10, 3), dtype=np.uint8)


def run(provider, references, mode="all"):
    return compare_image_multi(provider, IMAGE, references, threshold=0.9, mode=mode)


def test_all_requires_every_selected_person_on_a_distinct_face():
    assert run(SequenceProvider([A, B, C]), [A, B], "all")["matched"] is True
    assert run(SequenceProvider([A]), [A, B], "all")["matched"] is False
    assert run(SequenceProvider([A, A]), [A, B], "all")["matched"] is False
    assert run(SequenceProvider([A, B, C]), [A, B], "all")["matched"] is True


def test_one_selected_person_cannot_satisfy_all_but_can_satisfy_any():
    result = run(SequenceProvider([A, A]), [A, B], "all")
    assert result["matched"] is False
    assert result["matching_reference_indexes"] == []
    assert result["faces_detected"] == 2

    result = run(SequenceProvider([A, A]), [A, B], "any")
    assert result["matched"] is True
    assert result["matching_reference_indexes"] == [0]
    assert result["faces_detected"] == 2


def test_multiple_people_and_actual_face_count_across_one_image():
    result = run(SequenceProvider([A, B, C]), [C, A, B], "all")
    assert result["matched"] is True
    assert result["matching_reference_indexes"] == [0, 1, 2]
    assert result["faces_detected"] == 3


def test_empty_missing_and_duplicate_inputs():
    assert run(SequenceProvider([A]), [], "all")["matched"] is False
    assert run(SequenceProvider([]), [A], "all")["matched"] is False
    invalid_image = compare_image_multi(SequenceProvider([A]), np.array([1]), [A], 0.9, "all")
    assert invalid_image["matched"] is False
    assert invalid_image["faces_detected"] == 0
    missing = compare_image_multi(SequenceProvider([A]), IMAGE, [A, np.array([], dtype=np.float32)], 0.9, "all")
    assert missing["matched"] is False
    assert missing["missing_reference_indexes"] == [1]


def test_duplicate_reference_does_not_create_another_person():
    provider = SequenceProvider([A])
    result = compare_image_multi(provider, IMAGE, [A, A], 0.9, "all")
    assert result["matched"] is True
    assert result["duplicate_reference_indexes"] == [1]
    assert result["required_reference_count"] == 1


def test_inputs_are_not_mutated_and_mode_and_count_are_validated():
    references = [A.copy(), B.copy()]
    originals = [v.copy() for v in references]
    run(SequenceProvider([A, B]), references, "all")
    for value, original in zip(references, originals, strict=True):
        np.testing.assert_array_equal(value, original)
    with np.testing.assert_raises(ValueError):
        run(SequenceProvider([A]), [A], "invalid")
    with np.testing.assert_raises(ValueError):
        run(SequenceProvider([A]), [A] * 6, "all")


def test_existing_compare_image_checks_faces_beyond_the_largest():
    provider = SequenceProvider([A, B])
    result = compare_image(provider, IMAGE, B, threshold=0.9)
    assert result["matched"] is True
    assert result["confidence"] == 1.0
    assert result["faces_detected"] == 2
