from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.deps import get_cipher, get_session_record, require_csrf
from app.core.errors import NotFoundError, ValidationError
from app.core.security import TokenCipher, image_access_token, new_token, verify_image_access_token
from app.db.models import (
    GoogleToken,
    MatchRecord,
    ProcessedImage,
    ReferenceImage,
    ScanJob,
    SessionRecord,
    utcnow,
)
from app.db.session import get_db
from app.modules.drive import service as drive_service
from app.modules.recognition.people import (
    PEOPLE_SCANS,
    assign_member,
    find_cluster,
    merge_clusters,
    public_cluster,
    remove_cluster,
    remove_member,
    rename_cluster,
    split_cluster,
    undo_correction,
)
from app.modules.results.schemas import MatchOut
from app.modules.scan import dispatch
from app.modules.scan.runner import progress_fields
from app.modules.scan.schemas import ProgressOut, ScanIn, ScanStartOut

router = APIRouter(prefix="/scan", tags=["scan"])


def _owned_job(db: Session, job_id: str, session: SessionRecord) -> ScanJob:
    job = db.get(ScanJob, job_id)
    if job is None or job.session_id != session.id:
        raise NotFoundError("Scan job not found.")
    return job


def _to_progress(job: ScanJob) -> ProgressOut:
    return ProgressOut(
        job_id=job.id,
        state=job.state,
        message=job.message,
        started_at=job.started_at.isoformat() if job.started_at else None,
        finished_at=job.finished_at.isoformat() if job.finished_at else None,
        faces_detected=job.faces_detected,
        matching_photos=job.matching_photos,
        failed_images=job.failed_images,
        **progress_fields(job),
    )


@router.post("", response_model=ScanStartOut)
def start_scan(
    payload: ScanIn,
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(require_csrf),
    cipher: TokenCipher = Depends(get_cipher),
    settings: Settings = Depends(get_settings),
) -> ScanStartOut:
    token_record = db.get(GoogleToken, session.id)
    if token_record is None or token_record.revoked:
        raise ValidationError("Connect Google Drive first.")
    reference = db.get(ReferenceImage, payload.selfie_id)
    if reference is None or reference.session_id != session.id or reference.deleted_at or not reference.face_detected:
        raise ValidationError("A valid reference selfie with a visible face is required.")
    folder_name = drive_service.get_folder_name(db, session, cipher, settings, payload.folder_id)

    job = ScanJob(
        id=new_token(),
        session_id=session.id,
        folder_id=payload.folder_id,
        folder_name=folder_name,
        selfie_id=reference.id,
        state="pending",
    )
    db.add(job)
    db.commit()
    task_id, mode = dispatch.dispatch_scan(job.id, settings)
    job.task_id = task_id
    db.commit()
    return ScanStartOut(job_id=job.id, mode=mode)


class PeopleRenameIn(BaseModel):
    name: str = ""


class PeopleMergeIn(BaseModel):
    target_id: str


class PeopleSplitIn(BaseModel):
    member_indices: list[int]


class PeopleAssignIn(BaseModel):
    target_id: str


def _people_change(operation, *args) -> dict:  # noqa: ANN001
    try:
        result = operation(*args)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    return {"ok": True, "result": result}


@router.post("/{job_id}/people/undo")
def undo_people_correction(
    job_id: str, db: Session = Depends(get_db), session: SessionRecord = Depends(require_csrf)
) -> dict:
    _owned_job(db, job_id, session)
    return {"ok": undo_correction(job_id)}


@router.post("/{job_id}/people/{cluster_id}/rename")
def rename_people_cluster(
    job_id: str, cluster_id: str, payload: PeopleRenameIn,
    db: Session = Depends(get_db), session: SessionRecord = Depends(require_csrf),
) -> dict:
    _owned_job(db, job_id, session)
    return _people_change(rename_cluster, job_id, cluster_id, payload.name)


@router.post("/{job_id}/people/{cluster_id}/merge")
def merge_people_clusters(
    job_id: str, cluster_id: str, payload: PeopleMergeIn,
    db: Session = Depends(get_db), session: SessionRecord = Depends(require_csrf),
) -> dict:
    _owned_job(db, job_id, session)
    return _people_change(merge_clusters, job_id, cluster_id, payload.target_id)


@router.post("/{job_id}/people/{cluster_id}/split")
def split_people_cluster(
    job_id: str, cluster_id: str, payload: PeopleSplitIn,
    db: Session = Depends(get_db), session: SessionRecord = Depends(require_csrf),
) -> dict:
    _owned_job(db, job_id, session)
    return _people_change(split_cluster, job_id, cluster_id, payload.member_indices)


@router.post("/{job_id}/people/{cluster_id}/member/{member_index}/remove")
def remove_people_member(
    job_id: str, cluster_id: str, member_index: int,
    db: Session = Depends(get_db), session: SessionRecord = Depends(require_csrf),
) -> dict:
    _owned_job(db, job_id, session)
    return _people_change(remove_member, job_id, cluster_id, member_index)


@router.post("/{job_id}/people/{cluster_id}/member/{member_index}/exclude")
def exclude_people_member(
    job_id: str, cluster_id: str, member_index: int,
    db: Session = Depends(get_db), session: SessionRecord = Depends(require_csrf),
) -> dict:
    _owned_job(db, job_id, session)
    return _people_change(remove_member, job_id, cluster_id, member_index, True)


@router.post("/{job_id}/people/{cluster_id}/member/{member_index}/assign")
def assign_people_member(
    job_id: str, cluster_id: str, member_index: int, payload: PeopleAssignIn,
    db: Session = Depends(get_db), session: SessionRecord = Depends(require_csrf),
) -> dict:
    _owned_job(db, job_id, session)
    return _people_change(assign_member, job_id, cluster_id, member_index, payload.target_id)


@router.post("/{job_id}/people/{cluster_id}/remove")
def remove_people_cluster(
    job_id: str, cluster_id: str,
    db: Session = Depends(get_db), session: SessionRecord = Depends(require_csrf),
) -> dict:
    _owned_job(db, job_id, session)
    return _people_change(remove_cluster, job_id, cluster_id)


@router.get("/{job_id}/people")
def get_people(
    job_id: str,
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(get_session_record),
) -> dict:
    _owned_job(db, job_id, session)
    clusters = PEOPLE_SCANS.get(job_id, [])
    output = []
    for cluster in clusters:
        item = public_cluster(cluster)
        for member_index, member in enumerate(item["members"]):
            match_id = f"people_{job_id}_{cluster['id']}_member_{member_index}"
            token = image_access_token(match_id, session.id, session.image_secret, max_age_seconds=300)
            member["image_url"] = member["image_url"].split("?")[0] + f"?token={quote(token)}"
        item["representative_image_url"] = item["members"][0]["image_url"] if item["members"] else ""
        output.append(item)
    return {"items": output, "total": len(output)}


@router.get("/{job_id}/people/{cluster_id}/member/{member_index}/image")
def get_people_member_image(
    job_id: str,
    cluster_id: str,
    member_index: int,
    token: str = "",
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(get_session_record),
) -> FileResponse:
    _owned_job(db, job_id, session)
    cluster = find_cluster(job_id, cluster_id)
    match_id = f"people_{job_id}_{cluster_id}_member_{member_index}"
    if (
        cluster is None
        or member_index < 0
        or member_index >= len(cluster["members"])
        or not verify_image_access_token(token, match_id, session.id, session.image_secret, max_age_seconds=300)
    ):
        raise NotFoundError("Person image is unavailable or its access link has expired.")
    source = Path(cluster["members"][member_index].get("_file_path", ""))
    if not source.is_file():
        raise NotFoundError("Person image is unavailable.")
    return FileResponse(source, headers={"Cache-Control": "private, no-store, max-age=0"})


@router.get("/{job_id}", response_model=ProgressOut)
def get_progress(
    job_id: str,
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(get_session_record),
) -> ProgressOut:
    return _to_progress(_owned_job(db, job_id, session))


@router.post("/{job_id}/cancel")
def cancel_scan(
    job_id: str,
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(require_csrf),
) -> dict:
    job = _owned_job(db, job_id, session)
    if job.state not in ("pending", "discovering", "processing"):
        raise ValidationError("This scan is already finished.")
    job.cancelled = True
    job.state = "cancelled"
    job.finished_at = utcnow()
    db.commit()
    if job.task_id:
        try:
            from app.workers.celery_app import celery_app

            celery_app.control.revoke(job.task_id, terminate=True)
        except Exception:  # noqa: BLE001
            pass
    return {"job_id": job.id, "state": job.state}


@router.post("/{job_id}/retry")
def retry_scan(
    job_id: str,
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(require_csrf),
    settings: Settings = Depends(get_settings),
) -> dict:
    job = _owned_job(db, job_id, session)
    if job.state not in ("failed", "partially_completed", "cancelled"):
        raise ValidationError("Only failed or cancelled scans can be retried.")
    reference = db.get(ReferenceImage, job.selfie_id)
    if reference is None or reference.deleted_at or not reference.embedding:
        raise ValidationError("The temporary reference has expired. Add a new selfie and start a new scan.")
    for match in db.query(MatchRecord).filter(MatchRecord.job_id == job.id).all():
        Path(match.file_path or "").unlink(missing_ok=True)
        db.delete(match)
    db.query(ProcessedImage).filter(ProcessedImage.job_id == job.id).delete()
    job.state = "pending"
    job.cancelled = False
    job.total_images = 0
    job.processed_images = 0
    job.remaining_images = 0
    job.faces_detected = 0
    job.matching_photos = 0
    job.failed_images = 0
    job.percent = 0.0
    job.message = None
    job.next_page_token = None
    job.finished_at = None
    job.started_at = None
    db.commit()
    task_id, mode = dispatch.dispatch_scan(job.id, settings)
    job.task_id = task_id
    db.commit()
    return {"job_id": job.id, "state": job.state, "mode": mode}


@router.get("/{job_id}/results")
def get_results(
    job_id: str,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    date_from: str | None = Query(default=None, max_length=32),
    date_to: str | None = Query(default=None, max_length=32),
    db: Session = Depends(get_db),
    session: SessionRecord = Depends(get_session_record),
) -> dict:
    job = _owned_job(db, job_id, session)
    query = db.query(MatchRecord).filter(
        MatchRecord.job_id == job.id, MatchRecord.session_id == session.id
    )
    if date_from:
        query = query.filter(MatchRecord.modified_time >= date_from)
    if date_to:
        query = query.filter(MatchRecord.modified_time <= f"{date_to}T23:59:59")
    total = query.count()
    rows = (
        query.order_by(MatchRecord.confidence.desc()).offset(offset).limit(limit).all()
    )
    items = [
        MatchOut(
            id=row.id,
            image_id=row.image_id,
            name=row.name,
            confidence=row.confidence,
            modified_time=row.modified_time,
            review_status=row.review_status,
            image_url=f"/results/{row.id}/image?token="
            + image_access_token(row.id, session.id, session.image_secret),
        )
        for row in rows
        if row.file_path
    ]
    return {"items": [i.model_dump() for i in items], "total": total, "next_page_token": None}
