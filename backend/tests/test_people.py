import numpy as np

from app.modules.recognition.people import build_people_clusters, public_cluster


def test_people_collections_are_anonymous_and_embeddings_are_discarded():
    a = np.array([1.0, 0.0], dtype=np.float32)
    b = np.array([0.0, 1.0], dtype=np.float32)
    records = [
        {"embedding": a.copy(), "image_id": "1", "name": "a.jpg", "file_path": "1.img", "x": 1, "y": 1, "w": 2, "h": 2},
        {"embedding": a.copy(), "image_id": "2", "name": "b.jpg", "file_path": "2.img", "x": 3, "y": 3, "w": 4, "h": 4},
        {"embedding": b.copy(), "image_id": "1", "name": "a.jpg", "file_path": "1.img", "x": 8, "y": 8, "w": 4, "h": 4},
    ]
    originals = [record["embedding"].copy() for record in records]

    clusters = build_people_clusters(records, threshold=0.9, job_id="job")

    assert len(clusters) == 2
    assert clusters[0]["id"] == "person_001"
    assert clusters[0]["photo_count"] == 2
    assert clusters[0]["member_count"] == 2
    assert clusters[1]["member_count"] == 1
    assert clusters[0]["name"] is None
    serialized = repr([public_cluster(cluster) for cluster in clusters])
    assert "embedding" not in serialized
    assert "_file_path" not in serialized
    for value, original in zip((r["embedding"] for r in records), originals, strict=True):
        np.testing.assert_array_equal(value, original)


def test_empty_faces_make_no_people():
    assert build_people_clusters([], threshold=0.363, job_id="job") == []
