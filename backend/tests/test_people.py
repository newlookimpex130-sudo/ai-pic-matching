from copy import deepcopy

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


def test_cleanup_removes_clusters_undo_and_only_temporary_source(tmp_path):
    from app.modules.recognition import people

    source = tmp_path / "person-source.img"
    source.write_bytes(b"temporary")
    people.PEOPLE_SCANS["cleanup-job"] = [{"id": "person_001", "members": []}]
    people.UNDO_SCANS["cleanup-job"] = [[]]
    people.PEOPLE_FILES["cleanup-job"] = {str(source)}

    people.cleanup_people("cleanup-job")

    assert not source.exists()
    assert "cleanup-job" not in people.PEOPLE_SCANS
    assert "cleanup-job" not in people.UNDO_SCANS
    assert "cleanup-job" not in people.PEOPLE_FILES


def test_session_corrections_merge_split_rename_assign_remove_and_undo():
    from app.modules.recognition import people

    job_id = "corrections"
    original = [
        {"image_id": "1", "name": "a.jpg", "face_index": 0, "x": 0, "y": 0, "w": 1, "h": 1, "_file_path": "1.img"},
        {"image_id": "2", "name": "b.jpg", "face_index": 0, "x": 0, "y": 0, "w": 1, "h": 1, "_file_path": "2.img"},
    ]
    people.PEOPLE_SCANS[job_id] = [
        {"id": "person_001", "name": None, "title": "Person 1", "members": original[:1], "representative": {}, "representative_image_url": "", "photo_count": 1, "member_count": 1},
        {"id": "person_002", "name": None, "title": "Person 2", "members": original[1:], "representative": {}, "representative_image_url": "", "photo_count": 1, "member_count": 1},
    ]
    people._rebuild(job_id)
    people.UNDO_SCANS.pop(job_id, None)

    people.rename_cluster(job_id, "person_001", "Team")
    assert people._get_cluster(job_id, "person_001")["name"] == "Team"
    people.merge_clusters(job_id, "person_001", "person_002")
    assert len(people.PEOPLE_SCANS[job_id]) == 1
    people.undo_correction(job_id)
    assert len(people.PEOPLE_SCANS[job_id]) == 2
    assert people._get_cluster(job_id, "person_001")["name"] == "Team"
    people.undo_correction(job_id)
    assert people._get_cluster(job_id, "person_001")["name"] is None

    # Add a second member so splitting does not split every member.
    people._get_cluster(job_id, "person_001")["members"].append(deepcopy(original[0]))
    people._rebuild(job_id)
    new_id = people.split_cluster(job_id, "person_001", [0])
    assert len(people.PEOPLE_SCANS[job_id]) == 3
    assert len(people._get_cluster(job_id, new_id)["members"]) == 1
    people.assign_member(job_id, new_id, 0, "person_002")
    assert new_id not in {cluster["id"] for cluster in people.PEOPLE_SCANS[job_id]}
    people.remove_member(job_id, "person_002", 0)
    assert people._get_cluster(job_id, "person_002")["member_count"] >= 1
    people.remove_cluster(job_id, "person_002")
    assert len(people.PEOPLE_SCANS[job_id]) == 1
    people.undo_correction(job_id)
    assert len(people.PEOPLE_SCANS[job_id]) == 2
