"""Multi-reference matching with distinct-face assignment; no identity inference."""

from typing import Literal

import numpy as np

from app.modules.recognition.provider import FaceBox, FaceProvider

Mode = Literal["all", "any"]


def _unit(value: np.ndarray) -> np.ndarray:
    return value / (np.linalg.norm(value) or 1.0)


def _result() -> dict:
    return {
        "matched": False,
        "confidence": 0.0,
        "faces_detected": 0,
        "matching_reference_indexes": [],
        "missing_reference_indexes": [],
        "duplicate_reference_indexes": [],
        "required_reference_count": 0,
    }


def _find_assignment(scores: list[list[float]], threshold: float) -> list[tuple[int, int, float]] | None:
    if not scores:
        return None
    face_count = len(scores[0])

    def eligible(ref: int, used: frozenset[int]) -> list[int]:
        return [f for f in range(face_count) if f not in used and scores[ref][f] >= threshold]

    def visit(remaining: tuple[int, ...], used: frozenset[int], acc: list[tuple[int, int, float]]):
        if not remaining:
            return acc
        ref = min(remaining, key=lambda r: (len(eligible(r, used)), r))
        for face in sorted(eligible(ref, used), key=lambda f: (-scores[ref][f], f)):
            found = visit(
                tuple(r for r in remaining if r != ref),
                used | {face},
                acc + [(ref, face, scores[ref][face])],
            )
            if found is not None:
                return found
        return None

    return visit(tuple(range(len(scores))), frozenset(), [])


def compare_image_multi(
    provider: FaceProvider,
    image_bgr: np.ndarray,
    reference_embeddings: list[np.ndarray],
    threshold: float,
    mode: Mode = "all",
    face_records: list[dict] | None = None,
) -> dict:
    """Match references; optionally collect temporary per-face records without mutation."""
    if mode not in ("all", "any"):
        raise ValueError("mode must be 'all' or 'any'")
    if len(reference_embeddings) > 5:
        raise ValueError("a maximum of 5 reference embeddings is supported")

    result = _result()
    if not reference_embeddings:
        return result
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be between 0 and 1")

    unique: list[dict] = []
    for index, original in enumerate(reference_embeddings):
        raw = np.asarray(original, dtype=np.float32).flatten() if original is not None else np.array([], dtype=np.float32)
        if raw.size == 0 or not np.isfinite(raw).all() or not np.linalg.norm(raw):
            result["missing_reference_indexes"].append(index)
            continue
        vector = _unit(raw)
        duplicate = next(
            (entry for entry in unique if np.allclose(vector, entry["vector"], atol=1e-5, rtol=0.0)),
            None,
        )
        if duplicate is None:
            unique.append({"vector": vector, "members": [index]})
        else:
            duplicate["members"].append(index)
            result["duplicate_reference_indexes"].append(index)

    result["required_reference_count"] = len(unique)
    if result["missing_reference_indexes"] or not unique:
        return result

    if image_bgr is None or not image_bgr.size or image_bgr.ndim < 3:
        return result
    faces = sorted(provider.detect(image_bgr), key=lambda f: (f.x, f.y, f.w, f.h))
    result["faces_detected"] = len(faces)
    if not faces:
        return result

    face_vectors = []
    embedded_faces = []
    for face in faces:
        raw = np.asarray(provider.embed(image_bgr, face), dtype=np.float32).flatten()
        if raw.size and np.isfinite(raw).all() and np.linalg.norm(raw):
            face_vectors.append(_unit(raw))
            embedded_faces.append(face)

    if not face_vectors:
        return result
    if face_records is not None:
        face_records.extend(
            {
                "embedding": vector.copy(),
                "x": face.x, "y": face.y, "w": face.w, "h": face.h,
                "detection_score": face.detection_score,
            }
            for face, vector in zip(embedded_faces, face_vectors, strict=True)
        )
    scores = [
        [float(np.clip(provider.similarity(entry["vector"], face), -1.0, 1.0)) for face in face_vectors]
        for entry in unique
    ]
    maxima = [max(row) if row else 0.0 for row in scores]

    matched_canonical: list[int]
    confidence = 0.0
    if mode == "any":
        matched_canonical = [i for i, value in enumerate(maxima) if value >= threshold]
        if matched_canonical:
            confidence = max(maxima[i] for i in matched_canonical)
    else:
        assignment = _find_assignment(scores, threshold)
        matched_canonical = sorted(item[0] for item in assignment) if assignment else []
        if assignment:
            confidence = min(item[2] for item in assignment)

    matching_reference_indexes = sorted(
        member
        for i in matched_canonical
        for member in unique[i]["members"]
    )
    result.update(
        matched=bool(matched_canonical),
        confidence=round(confidence, 4),
        matching_reference_indexes=matching_reference_indexes,
    )
    return result
