from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.database import get_db
from app.models import Circular, EligibilityRule, RequiredDocument, Scholarship, User
from app.schemas import CircularOut, CircularTextRequest, CircularUrlRequest
from app.security import get_current_user
from app.serializers import serialize_circular
from app.services.extractor import extract_scholarships_from_text
from app.services.parser import (
    clean_text,
    extract_text_from_pdf,
    fetch_text_from_url,
    sha256_bytes,
    sha256_text,
)

router = APIRouter(prefix="/api/circulars", tags=["circulars"])


def _persist_circular_with_extraction(
    db: Session,
    user: User,
    title: str,
    source_type: str,
    raw_text: str,
    page_count: int,
    file_hash: str,
    file_name: str | None = None,
    source_url: str | None = None,
) -> Circular:
    extracted_list, method = extract_scholarships_from_text(raw_text, title_hint=title)

    any_low_conf = any(s.confidence < 0.75 for s in extracted_list)
    circular_status = "needs_review" if (any_low_conf or method.startswith("fallback")) else "published"

    circular = Circular(
        uploaded_by=user.id,
        title=title[:250],
        source_type=source_type,
        file_name=file_name,
        source_url=source_url,
        file_hash=file_hash,
        raw_text=raw_text,
        page_count=page_count,
        extraction_method=method,
        status=circular_status,
    )
    db.add(circular)
    db.flush()

    for item in extracted_list:
        parsed_date = None
        if item.last_date:
            try:
                parsed_date = date.fromisoformat(item.last_date)
            except ValueError:
                parsed_date = None

        ver_status = "needs_review" if (item.confidence < 0.75 or method.startswith("fallback")) else "published"
        scholarship = Scholarship(
            circular_id=circular.id,
            name=item.name,
            provider=item.provider,
            provider_type=item.provider_type,
            description=item.description,
            amount_min=item.amount_min,
            amount_max=item.amount_max,
            amount_text=item.amount_text,
            last_date=parsed_date,
            last_date_raw=item.last_date_raw,
            apply_url=item.apply_url or source_url,
            application_steps=item.application_steps,
            verification_status=ver_status,
            extraction_confidence=item.confidence,
            is_active=True,
        )
        db.add(scholarship)
        db.flush()

        for rule in item.eligibility_rules:
            db.add(
                EligibilityRule(
                    scholarship_id=scholarship.id,
                    group_id=rule.group_id,
                    field=rule.field,
                    operator=rule.operator,
                    value_json=rule.value,
                    is_mandatory=rule.is_mandatory,
                    is_soft_preference=rule.is_soft_preference,
                    description=rule.description,
                    raw_quote=rule.raw_quote,
                    source_page=rule.source_page,
                    confidence=rule.confidence,
                )
            )

        for doc in item.required_documents:
            db.add(
                RequiredDocument(
                    scholarship_id=scholarship.id,
                    doc_name=doc.doc_name,
                    is_mandatory=doc.is_mandatory,
                    notes=doc.notes,
                    raw_quote=doc.raw_quote,
                    source_page=doc.source_page,
                )
            )

    db.commit()
    return (
        db.query(Circular)
        .options(
            joinedload(Circular.scholarships).joinedload(Scholarship.rules),
            joinedload(Circular.scholarships).joinedload(Scholarship.documents),
        )
        .filter(Circular.id == circular.id)
        .first()
    )


@router.get("", response_model=list[CircularOut])
def list_circulars(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    circulars = (
        db.query(Circular)
        .options(
            joinedload(Circular.scholarships).joinedload(Scholarship.rules),
            joinedload(Circular.scholarships).joinedload(Scholarship.documents),
        )
        .order_by(Circular.created_at.desc())
        .limit(50)
        .all()
    )
    return [serialize_circular(c, user.profile) for c in circulars]


@router.post("/upload", response_model=CircularOut)
async def upload_circular_pdf(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    filename = file.filename or "circular.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported for file upload.")

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB limit.",
        )

    file_hash = sha256_bytes(content)
    existing = (
        db.query(Circular)
        .options(
            joinedload(Circular.scholarships).joinedload(Scholarship.rules),
            joinedload(Circular.scholarships).joinedload(Scholarship.documents),
        )
        .filter(Circular.file_hash == file_hash)
        .first()
    )
    if existing:
        return serialize_circular(existing, user.profile)

    try:
        raw_text, page_count = extract_text_from_pdf(content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    title = filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " ").strip() or "Scholarship Circular"
    circular = _persist_circular_with_extraction(
        db=db,
        user=user,
        title=title,
        source_type="pdf",
        raw_text=raw_text,
        page_count=page_count,
        file_hash=file_hash,
        file_name=filename,
    )
    return serialize_circular(circular, user.profile)


@router.post("/url", response_model=CircularOut)
def parse_circular_url(
    payload: CircularUrlRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        raw_text, fetched_title = fetch_text_from_url(payload.url.strip())
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Failed to fetch URL: {exc}")

    file_hash = sha256_text(payload.url.strip())
    existing = (
        db.query(Circular)
        .options(
            joinedload(Circular.scholarships).joinedload(Scholarship.rules),
            joinedload(Circular.scholarships).joinedload(Scholarship.documents),
        )
        .filter(Circular.file_hash == file_hash)
        .first()
    )
    if existing:
        return serialize_circular(existing, user.profile)

    title = (payload.title or "").strip() or fetched_title

    circular = _persist_circular_with_extraction(
        db=db,
        user=user,
        title=title,
        source_type="url",
        raw_text=raw_text,
        page_count=1,
        file_hash=file_hash,
        source_url=payload.url.strip(),
    )
    return serialize_circular(circular, user.profile)


@router.post("/text", response_model=CircularOut)
def parse_circular_text(
    payload: CircularTextRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cleaned = clean_text(payload.text)
    if len(cleaned) < 20:
        raise HTTPException(status_code=400, detail="Please paste at least 20 characters of text.")

    raw_text = cleaned if cleaned.startswith("[PAGE") else f"[PAGE 1]\n{cleaned}"
    file_hash = sha256_text(raw_text)
    existing = (
        db.query(Circular)
        .options(
            joinedload(Circular.scholarships).joinedload(Scholarship.rules),
            joinedload(Circular.scholarships).joinedload(Scholarship.documents),
        )
        .filter(Circular.file_hash == file_hash)
        .first()
    )
    if existing:
        return serialize_circular(existing, user.profile)

    circular = _persist_circular_with_extraction(
        db=db,
        user=user,
        title=payload.title.strip(),
        source_type="text",
        raw_text=raw_text,
        page_count=1,
        file_hash=file_hash,
    )
    return serialize_circular(circular, user.profile)
