from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import StudentProfile, User
from app.schemas import StudentProfileIn, StudentProfileOut
from app.security import get_current_user
from app.services.eligibility import compute_profile_completeness

router = APIRouter(prefix="/api/profile", tags=["profile"])


def _to_profile_out(profile: StudentProfile) -> StudentProfileOut:
    pct, missing = compute_profile_completeness(profile)
    return StudentProfileOut(
        id=profile.id,
        user_id=profile.user_id,
        dob=profile.dob,
        gender=profile.gender,
        category=profile.category,
        state=profile.state,
        disability_status=profile.disability_status,
        annual_family_income=float(profile.annual_family_income)
        if profile.annual_family_income is not None
        else None,
        education_level=profile.education_level,
        course=profile.course,
        year_of_study=profile.year_of_study,
        institution_type=profile.institution_type,
        marks_percentage=float(profile.marks_percentage)
        if profile.marks_percentage is not None
        else None,
        hosteller=profile.hosteller,
        is_first_gen=profile.is_first_gen,
        completeness=pct,
        missing_fields=missing,
        updated_at=profile.updated_at,
    )


@router.get("", response_model=StudentProfileOut)
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    if not profile:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return _to_profile_out(profile)


@router.put("", response_model=StudentProfileOut)
def update_profile(
    payload: StudentProfileIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    if not profile:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)

    data = payload.model_dump()
    for key, value in data.items():
        if isinstance(value, str):
            value = value.strip() or None
        setattr(profile, key, value)

    db.commit()
    db.refresh(profile)
    return _to_profile_out(profile)
