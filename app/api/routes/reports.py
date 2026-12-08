from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import Application, Report, User
from app.schemas.report import ReportGenerateRequest, ReportRead
from app.services.report_service import _document_metadata, _payload, serialize_payload
from app.storage.report_storage import delete_report, resolve_report, store_report

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])

def _accessible(row: Report, user: User) -> bool:
    return row.owner_user_id == user.id and (user.role != "administrator" or row.authorization_scope.get("operational_only") is True)

@router.post("/generate", response_model=ReportRead, status_code=201)
def generate_report(request: ReportGenerateRequest, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    payload, source, versions, scope = _payload(session, user, request)
    metadata = _document_metadata(request.report_type, source, versions, user)
    document = {**payload, "_report_metadata": metadata}
    row = Report(owner_user_id=user.id, report_type=request.report_type, report_format=request.format, status="generating", report_data=document, source_ids=source, source_versions=versions, authorization_scope=scope)
    session.add(row); session.flush()
    uri = None
    try:
        content, content_type, extension = serialize_payload(document, request.format, request.report_type.replace("_", " ").title(), metadata)
        uri, checksum, size = store_report(row.id, content, extension)
        row.storage_uri = uri; row.content_sha256 = checksum; row.file_size_bytes = size; row.content_type = content_type; row.status = "completed"
    except Exception as exc:
        delete_report(uri)
        session.delete(row)
        raise HTTPException(status_code=422, detail="Report could not be generated") from exc
    return row

@router.get("", response_model=list[ReportRead])
def list_reports(user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    return list(session.scalars(select(Report).where(Report.owner_user_id == user.id).order_by(Report.created_at.desc())).all())

@router.get("/{report_id}", response_model=ReportRead)
def get_report(report_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    row = session.get(Report, report_id)
    if row is None or not _accessible(row, user): raise HTTPException(404, "Report not found")
    return row

@router.get("/{report_id}/download")
def download_report(report_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    row = session.get(Report, report_id)
    if row is None or not _accessible(row, user) or row.stale: raise HTTPException(404 if row is None else 409, "Report is unavailable")
    if user.role == "employer":
        application_ids = row.authorization_scope.get("application_ids", [])
        if application_ids:
            active = {str(item.id) for item in session.scalars(select(Application).where(Application.id.in_(application_ids), Application.status == "submitted")).all()}
            if active != set(application_ids):
                row.stale = True; row.stale_reason = "Application authorization changed"; raise HTTPException(409, "Report authorization is no longer valid")
    try: path = resolve_report(row.storage_uri)
    except FileNotFoundError as exc: raise HTTPException(404, "Report file is unavailable") from exc
    return FileResponse(path, media_type=row.content_type, filename=f"cv_analyzer_report_{row.id}.{row.report_format}")

@router.delete("/{report_id}", status_code=204)
def remove_report(report_id: UUID, user: User = Depends(get_current_user), session: Session = Depends(get_db)):
    row = session.get(Report, report_id)
    if row is None or not _accessible(row, user): raise HTTPException(404, "Report not found")
    delete_report(row.storage_uri); session.delete(row)
