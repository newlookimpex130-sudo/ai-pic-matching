from fastapi import APIRouter, Depends

from app.core.deps import get_session_record
from app.db.models import SessionRecord
from app.modules.auth.router import router as auth_router
from app.modules.drive.router import router as drive_router
from app.modules.results.router import router as results_router
from app.modules.scan.router import router as scan_router
from app.modules.selfie.router import router as selfie_router

api_router = APIRouter(prefix="/api/v1")


@api_router.get("/csrf", include_in_schema=False)
def csrf(session: SessionRecord = Depends(get_session_record)) -> dict:
    return {"csrf_token": session.csrf_token}


api_router.include_router(auth_router)
api_router.include_router(drive_router)
api_router.include_router(selfie_router)
api_router.include_router(scan_router)
api_router.include_router(results_router)
