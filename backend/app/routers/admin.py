from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Scholarship, User
from app.schemas import ScholarshipAdminUpdate, ScholarshipOut
from app.security import require_admin
from app.serializers import serialize_scholarship

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/review-queue", response_model=list[ScholarshipOut])
def review_queue(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    items = (
        db.query(Scholarship)
        .options(joinedload(Scholarship.rules), joinedload(Scholarship.documents))
        .order_by(Scholarship.created_at.desc())
        .all()
    )
    return [serialize_scholarship(s) for s in items]


@router.put("/scholarships/{scholarship_id}", response_model=ScholarshipOut)
def update_scholarship(
    scholarship_id: int,
    payload: ScholarshipAdminUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    sch = (
        db.query(Scholarship)
        .options(joinedload(Scholarship.rules), joinedload(Scholarship.documents))
        .filter(Scholarship.id == scholarship_id)
        .first()
    )
    if not sch:
        raise HTTPException(status_code=404, detail="Scholarship not found.")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(sch, field, value)

    db.commit()
    db.refresh(sch)
    return serialize_scholarship(sch)


@router.delete("/scholarships/{scholarship_id}")
def delete_scholarship(
    scholarship_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    sch = db.get(Scholarship, scholarship_id)
    if not sch:
        raise HTTPException(status_code=404, detail="Scholarship not found.")
    db.delete(sch)
    db.commit()
    return {"deleted": True}
