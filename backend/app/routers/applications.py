from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import ChecklistProgress, RequiredDocument, Scholarship, StudentApplication, User
from app.schemas import ApplicationCreate, ApplicationUpdate, ChecklistToggle
from app.security import get_current_user
from app.serializers import serialize_scholarship

router = APIRouter(prefix="/api/applications", tags=["applications"])


def _serialize_app(app_row: StudentApplication, user: User) -> dict:
    sch = app_row.scholarship
    docs = sch.documents or []
    ready_map = {item.document_id: item.is_ready for item in (app_row.checklist_items or [])}
    checklist = [
        {
            "document_id": doc.id,
            "doc_name": doc.doc_name,
            "is_mandatory": doc.is_mandatory,
            "notes": doc.notes,
            "is_ready": bool(ready_map.get(doc.id, False)),
        }
        for doc in docs
    ]
    total = len(checklist)
    ready_count = sum(1 for item in checklist if item["is_ready"])
    readiness = round((ready_count / total) * 100) if total else 100

    return {
        "id": app_row.id,
        "scholarship_id": app_row.scholarship_id,
        "status": app_row.status,
        "notes": app_row.notes,
        "reminder_enabled": app_row.reminder_enabled,
        "updated_at": app_row.updated_at.isoformat() if app_row.updated_at else None,
        "readiness_percentage": readiness,
        "ready_count": ready_count,
        "total_docs": total,
        "checklist": checklist,
        "scholarship": serialize_scholarship(sch, user.profile).model_dump(mode="json"),
    }


@router.get("")
def list_applications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(StudentApplication)
        .options(
            joinedload(StudentApplication.scholarship).joinedload(Scholarship.rules),
            joinedload(StudentApplication.scholarship).joinedload(Scholarship.documents),
            joinedload(StudentApplication.checklist_items),
        )
        .filter(StudentApplication.user_id == user.id)
        .order_by(StudentApplication.updated_at.desc())
        .all()
    )
    return [_serialize_app(r, user) for r in rows]


@router.post("")
def save_application(
    payload: ApplicationCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sch = db.get(Scholarship, payload.scholarship_id)
    if not sch:
        raise HTTPException(status_code=404, detail="Scholarship not found.")

    app_row = (
        db.query(StudentApplication)
        .filter(
            StudentApplication.user_id == user.id,
            StudentApplication.scholarship_id == payload.scholarship_id,
        )
        .first()
    )
    if app_row:
        app_row.status = payload.status
        if payload.notes is not None:
            app_row.notes = payload.notes
        app_row.reminder_enabled = payload.reminder_enabled
    else:
        app_row = StudentApplication(
            user_id=user.id,
            scholarship_id=payload.scholarship_id,
            status=payload.status,
            notes=payload.notes,
            reminder_enabled=payload.reminder_enabled,
        )
        db.add(app_row)

    db.commit()
    app_row = (
        db.query(StudentApplication)
        .options(
            joinedload(StudentApplication.scholarship).joinedload(Scholarship.rules),
            joinedload(StudentApplication.scholarship).joinedload(Scholarship.documents),
            joinedload(StudentApplication.checklist_items),
        )
        .filter(StudentApplication.id == app_row.id)
        .first()
    )
    return _serialize_app(app_row, user)


@router.patch("/{application_id}")
def update_application(
    application_id: int,
    payload: ApplicationUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = (
        db.query(StudentApplication)
        .options(
            joinedload(StudentApplication.scholarship).joinedload(Scholarship.rules),
            joinedload(StudentApplication.scholarship).joinedload(Scholarship.documents),
            joinedload(StudentApplication.checklist_items),
        )
        .filter(
            StudentApplication.id == application_id,
            StudentApplication.user_id == user.id,
        )
        .first()
    )
    if not app_row:
        raise HTTPException(status_code=404, detail="Application not found.")

    if payload.status is not None:
        app_row.status = payload.status
    if payload.notes is not None:
        app_row.notes = payload.notes
    if payload.reminder_enabled is not None:
        app_row.reminder_enabled = payload.reminder_enabled
    db.commit()
    db.refresh(app_row)
    return _serialize_app(app_row, user)


@router.delete("/{application_id}")
def delete_application(
    application_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = (
        db.query(StudentApplication)
        .filter(
            StudentApplication.id == application_id,
            StudentApplication.user_id == user.id,
        )
        .first()
    )
    if not app_row:
        raise HTTPException(status_code=404, detail="Application not found.")
    db.delete(app_row)
    db.commit()
    return {"deleted": True}


@router.patch("/{application_id}/checklist/{document_id}")
def toggle_checklist_item(
    application_id: int,
    document_id: int,
    payload: ChecklistToggle,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = (
        db.query(StudentApplication)
        .filter(
            StudentApplication.id == application_id,
            StudentApplication.user_id == user.id,
        )
        .first()
    )
    if not app_row:
        raise HTTPException(status_code=404, detail="Application not found.")

    doc = (
        db.query(RequiredDocument)
        .filter(
            RequiredDocument.id == document_id,
            RequiredDocument.scholarship_id == app_row.scholarship_id,
        )
        .first()
    )
    if not doc:
        raise HTTPException(
            status_code=404,
            detail="Document not found for this scholarship application.",
        )

    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    item = (
        db.query(ChecklistProgress)
        .filter(
            ChecklistProgress.application_id == application_id,
            ChecklistProgress.document_id == document_id,
        )
        .first()
    )
    if item:
        item.is_ready = payload.is_ready
        item.checked_at = now_utc if payload.is_ready else None
    else:
        item = ChecklistProgress(
            application_id=application_id,
            document_id=document_id,
            is_ready=payload.is_ready,
            checked_at=now_utc if payload.is_ready else None,
        )
        db.add(item)

    db.commit()
    return {"application_id": application_id, "document_id": document_id, "is_ready": payload.is_ready}
