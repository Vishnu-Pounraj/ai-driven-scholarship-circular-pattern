from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Scholarship, User
from app.schemas import ScholarshipOut
from app.security import get_optional_user
from app.serializers import serialize_scholarship

router = APIRouter(prefix="/api/scholarships", tags=["scholarships"])


@router.get("", response_model=list[ScholarshipOut])
def list_scholarships(
    q: str | None = Query(default=None),
    status: str | None = Query(default=None),
    provider_type: str | None = Query(default=None),
    sort: str = Query(default="match"),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Scholarship)
        .options(joinedload(Scholarship.rules), joinedload(Scholarship.documents))
        .filter(Scholarship.is_active.is_(True))
    )
    if provider_type and provider_type != "all":
        query = query.filter(Scholarship.provider_type == provider_type)

    scholarships = query.all()
    profile = user.profile if user else None

    results: list[ScholarshipOut] = []
    q_low = q.strip().lower() if q else None
    for sch in scholarships:
        if q_low:
            haystack = f"{sch.name} {sch.provider} {sch.description or ''}".lower()
            if q_low not in haystack:
                continue
        item = serialize_scholarship(sch, profile)
        if status and status != "all":
            if not item.evaluation or item.evaluation.status != status:
                continue
        results.append(item)

    if sort == "deadline":
        results.sort(key=lambda x: x.last_date or date(2099, 12, 31))
    elif sort == "amount":
        results.sort(key=lambda x: -(x.amount_max or x.amount_min or 0))
    else:
        status_rank = {"eligible": 0, "partially_eligible": 1, "not_eligible": 2}
        results.sort(
            key=lambda x: (
                status_rank.get(x.evaluation.status, 3) if x.evaluation else 3,
                -(x.evaluation.match_score if x.evaluation else 0),
                x.last_date or date(2099, 12, 31),
            )
        )
    return results


@router.get("/{scholarship_id}", response_model=ScholarshipOut)
def get_scholarship(
    scholarship_id: int,
    user: User | None = Depends(get_optional_user),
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
    profile = user.profile if user else None
    return serialize_scholarship(sch, profile)
