from datetime import date

from app.models import Circular, Scholarship, StudentProfile
from app.schemas import CircularOut, DocumentOut, RuleOut, ScholarshipOut
from app.services.eligibility import evaluate_scholarship


def serialize_scholarship(
    scholarship: Scholarship, profile: StudentProfile | None = None
) -> ScholarshipOut:
    days_remaining = None
    if scholarship.last_date:
        days_remaining = (scholarship.last_date - date.today()).days

    evaluation = evaluate_scholarship(scholarship, profile) if profile is not None else None

    return ScholarshipOut(
        id=scholarship.id,
        circular_id=scholarship.circular_id,
        name=scholarship.name,
        provider=scholarship.provider,
        provider_type=scholarship.provider_type,
        description=scholarship.description,
        amount_min=float(scholarship.amount_min) if scholarship.amount_min is not None else None,
        amount_max=float(scholarship.amount_max) if scholarship.amount_max is not None else None,
        amount_text=scholarship.amount_text,
        last_date=scholarship.last_date,
        last_date_raw=scholarship.last_date_raw,
        days_remaining=days_remaining,
        apply_url=scholarship.apply_url,
        application_steps=scholarship.application_steps or [],
        verification_status=scholarship.verification_status,
        extraction_confidence=float(scholarship.extraction_confidence or 0.8),
        is_active=scholarship.is_active,
        rules=[
            RuleOut(
                id=r.id,
                group_id=r.group_id,
                field=r.field,
                operator=r.operator,
                value_json=r.value_json,
                is_mandatory=r.is_mandatory,
                is_soft_preference=r.is_soft_preference,
                description=r.description,
                raw_quote=r.raw_quote,
                source_page=r.source_page,
                confidence=float(r.confidence or 0.8),
            )
            for r in (scholarship.rules or [])
        ],
        documents=[
            DocumentOut(
                id=d.id,
                doc_name=d.doc_name,
                is_mandatory=d.is_mandatory,
                notes=d.notes,
                raw_quote=d.raw_quote,
                source_page=d.source_page,
            )
            for d in (scholarship.documents or [])
        ],
        evaluation=evaluation,
    )


def serialize_circular(circular: Circular, profile: StudentProfile | None = None) -> CircularOut:
    return CircularOut(
        id=circular.id,
        title=circular.title,
        source_type=circular.source_type,
        file_name=circular.file_name,
        source_url=circular.source_url,
        page_count=circular.page_count,
        extraction_method=circular.extraction_method,
        status=circular.status,
        error_message=circular.error_message,
        created_at=circular.created_at,
        scholarships=[serialize_scholarship(s, profile) for s in (circular.scholarships or [])],
    )
