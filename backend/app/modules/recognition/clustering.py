"""Deterministic anonymous clustering for normalized face embeddings."""

import numpy as np


def _unit(vector: np.ndarray) -> np.ndarray:
    value = np.asarray(vector, dtype=np.float32).flatten()
    return value / (np.linalg.norm(value) or 1.0)


def cluster_embeddings(embeddings: list[np.ndarray], threshold: float = 0.363) -> list[list[int]]:
    """Group embedding indexes by cosine similarity; no identities are inferred."""
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be between 0 and 1")
    if not embeddings:
        return []

    clusters: list[list[int]] = []
    members: list[list[np.ndarray]] = []
    centroids: list[np.ndarray] = []

    for index, embedding in enumerate(embeddings):
        vector = _unit(embedding)
        if not clusters:
            clusters.append([index])
            members.append([vector])
            centroids.append(vector)
            continue

        similarities = [float(np.clip(np.dot(vector, centroid), -1.0, 1.0)) for centroid in centroids]
        best = int(np.argmax(similarities))
        if similarities[best] >= threshold:
            clusters[best].append(index)
            members[best].append(vector)
            centroids[best] = _unit(np.mean(members[best], axis=0))
        else:
            clusters.append([index])
            members.append([vector])
            centroids.append(vector)

    return clusters
