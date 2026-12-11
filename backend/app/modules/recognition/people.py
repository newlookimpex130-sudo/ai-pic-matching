"""Ephemeral anonymous People Collections; embeddings are discarded after clustering."""

from app.modules.recognition.clustering import cluster_embeddings

PEOPLE_SCANS: dict[str, list[dict]] = {}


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
