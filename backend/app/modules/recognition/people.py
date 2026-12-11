"""Ephemeral anonymous People Collections; embeddings are discarded after clustering."""

from copy import deepcopy

from app.modules.recognition.clustering import cluster_embeddings

PEOPLE_SCANS: dict[str, list[dict]] = {}
UNDO_SCANS: dict[str, list[list[dict]]] = {}
PEOPLE_FILES: dict[str, set[str]] = {}


def _get_cluster(job_id: str, cluster_id: str) -> dict:
    cluster = next((item for item in PEOPLE_SCANS.get(job_id, []) if item["id"] == cluster_id), None)
    if cluster is None:
        raise ValueError("People collection not found.")
    return cluster


def _rebuild(job_id: str) -> None:
    clusters = PEOPLE_SCANS.get(job_id, [])
    for cluster in clusters:
        members = cluster["members"]
        for member_index, member in enumerate(members):
            member["image_url"] = f"/scan/{job_id}/people/{cluster['id']}/member/{member_index}/image"
        cluster["member_count"] = len(members)
        cluster["photo_count"] = len({member.get("image_id", "") for member in members})
        if members:
            representative = {k: v for k, v in members[0].items() if k != "_file_path"}
            cluster["representative"] = representative
            cluster["representative_image_url"] = members[0]["image_url"]
        else:
            cluster["representative"] = {}
            cluster["representative_image_url"] = ""


def _snapshot(job_id: str) -> None:
    UNDO_SCANS.setdefault(job_id, []).append(deepcopy(PEOPLE_SCANS.get(job_id, [])))
    if len(UNDO_SCANS[job_id]) > 50:
        UNDO_SCANS[job_id].pop(0)


def _new_cluster_id(job_id: str) -> str:
    used = {cluster["id"] for cluster in PEOPLE_SCANS.get(job_id, [])}
    number = len(used) + 1
    while f"person_{number:03d}" in used:
        number += 1
    return f"person_{number:03d}"


def rename_cluster(job_id: str, cluster_id: str, name: str) -> None:
    cluster = _get_cluster(job_id, cluster_id)
    _snapshot(job_id)
    cleaned = name.strip()[:80]
    cluster["name"] = cleaned or None
    _rebuild(job_id)


def merge_clusters(job_id: str, source_id: str, target_id: str) -> None:
    if source_id == target_id:
        raise ValueError("Choose a different collection to merge.")
    source = _get_cluster(job_id, source_id)
    target = _get_cluster(job_id, target_id)
    _snapshot(job_id)
    target["members"].extend(source["members"])
    PEOPLE_SCANS[job_id].remove(source)
    _rebuild(job_id)


def split_cluster(job_id: str, cluster_id: str, member_indices: list[int]) -> str:
    cluster = _get_cluster(job_id, cluster_id)
    if not member_indices or len(set(member_indices)) != len(member_indices):
        raise ValueError("Choose at least one member; choices must not repeat.")
    if any(index < 0 or index >= len(cluster["members"]) for index in member_indices):
        raise ValueError("Member index out of range.")
    if len(member_indices) == len(cluster["members"]):
        raise ValueError("Splitting every member would create no remaining collection.")
    _snapshot(job_id)
    selected = set(member_indices)
    split_members = [member for index, member in enumerate(cluster["members"]) if index in selected]
    cluster["members"] = [member for index, member in enumerate(cluster["members"]) if index not in selected]
    new_id = _new_cluster_id(job_id)
    PEOPLE_SCANS[job_id].append({
        **deepcopy(cluster), "id": new_id, "name": None,
        "title": new_id.replace("_", " ").title(), "members": split_members,
    })
    _rebuild(job_id)
    return new_id


def remove_member(job_id: str, cluster_id: str, member_index: int, exclude: bool = False) -> None:
    del exclude  # Removal and exclusion affect cluster membership, not source photos.
    cluster = _get_cluster(job_id, cluster_id)
    if member_index < 0 or member_index >= len(cluster["members"]):
        raise ValueError("Member index out of range.")
    _snapshot(job_id)
    cluster["members"].pop(member_index)
    if not cluster["members"]:
        PEOPLE_SCANS[job_id].remove(cluster)
    _rebuild(job_id)


def remove_cluster(job_id: str, cluster_id: str) -> None:
    cluster = _get_cluster(job_id, cluster_id)
    _snapshot(job_id)
    PEOPLE_SCANS[job_id].remove(cluster)
    _rebuild(job_id)


def assign_member(job_id: str, source_id: str, member_index: int, target_id: str) -> None:
    if source_id == target_id:
        raise ValueError("Choose a different destination collection.")
    source = _get_cluster(job_id, source_id)
    target = _get_cluster(job_id, target_id)
    if member_index < 0 or member_index >= len(source["members"]):
        raise ValueError("Member index out of range.")
    _snapshot(job_id)
    member = source["members"].pop(member_index)
    target["members"].append(member)
    if not source["members"]:
        PEOPLE_SCANS[job_id].remove(source)
    _rebuild(job_id)


def undo_correction(job_id: str) -> bool:
    snapshots = UNDO_SCANS.get(job_id, [])
    if not snapshots:
        return False
    PEOPLE_SCANS[job_id] = snapshots.pop()
    return True


def build_people_clusters(records: list[dict], threshold: float, job_id: str) -> list[dict]:
    if not records:
        return []
    groups = cluster_embeddings([record["embedding"] for record in records], threshold=threshold)
    collections = []
    for number, group in enumerate(groups, 1):
        cluster_id = f"person_{number:03d}"
        members = []
        for member_index, source_index in enumerate(group):
            source = records[source_index]
            members.append({
                "image_id": source.get("image_id", ""),
                "name": source.get("name", ""),
                "face_index": source.get("face_index", 0),
                "x": source.get("x", 0), "y": source.get("y", 0),
                "w": source.get("w", 0), "h": source.get("h", 0),
                "image_url": f"/scan/{job_id}/people/{cluster_id}/member/{member_index}/image",
                "_file_path": source.get("file_path", ""),
            })
        representative = members[0]
        collections.append({
            "id": cluster_id,
            "name": None,
            "title": f"Person {number}",
            "photo_count": len({m["image_id"] for m in members}),
            "member_count": len(members),
            "representative_image_url": f"/scan/{job_id}/people/{cluster_id}/image",
            "representative": {k: v for k, v in representative.items() if k != "_file_path"},
            "members": members,
        })
    return collections


def public_cluster(cluster: dict) -> dict:
    return {
        **cluster,
        "representative": {k: v for k, v in cluster["representative"].items() if k != "_file_path"},
        "members": [{k: v for k, v in member.items() if k != "_file_path"} for member in cluster["members"]],
    }


def find_cluster(job_id: str, cluster_id: str) -> dict | None:
    return next((cluster for cluster in PEOPLE_SCANS.get(job_id, []) if cluster["id"] == cluster_id), None)


def cleanup_people(job_id: str) -> None:
    PEOPLE_SCANS.pop(job_id, None)
    UNDO_SCANS.pop(job_id, None)
    from pathlib import Path

    source_files = PEOPLE_FILES.pop(job_id, set())
    for source in source_files:
        Path(source).unlink(missing_ok=True)
