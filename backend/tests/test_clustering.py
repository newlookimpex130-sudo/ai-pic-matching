import numpy as np

from app.modules.recognition.clustering import cluster_embeddings


def test_clusters_recurring_anonymous_faces_without_mutation():
    vectors = [
        np.array([1.0, 0.0, 0.0]),
        np.array([0.99, 0.01, 0.0]),
        np.array([0.0, 1.0, 0.0]),
        np.array([0.0, 0.99, 0.01]),
        np.array([0.0, 0.0, 1.0]),
    ]
    originals = [v.copy() for v in vectors]

    clusters = cluster_embeddings(vectors, threshold=0.9)

    assert clusters == [[0, 1], [2, 3], [4]]
    for value, original in zip(vectors, originals, strict=True):
        np.testing.assert_array_equal(value, original)


def test_empty_input_returns_no_clusters():
    assert cluster_embeddings([], threshold=0.363) == []
