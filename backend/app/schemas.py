from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


# ---------- Auth ----------
class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=190)
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Profile ----------
class StudentProfileIn(BaseModel):
    dob: date | None = None
    gender: str | None = None
    category: str | None = None
    state: str | None = None
    disability_status: bool | None = False
    annual_family_income: float | None = Field(default=None, ge=0)
    education_level: str | None = None
    course: str | None = None
    year_of_study: int | None = Field(default=None, ge=1, le=10)
    institution_type: str | None = None
    marks_percentage: float | None = Field(default=None, ge=0, le=100)
    hosteller: bool | None = None
    is_first_gen: bool | None = None


class StudentProfileOut(StudentProfileIn):
    id: int
    user_id: int
    completeness: int = 0
    missing_fields: list[str] = Field(default_factory=list)
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}


# ---------- Extraction ----------
class ExtractedRule(BaseModel):
    group_id: str = "default"
    field: str
    operator: str
    value: Any
    is_mandatory: bool = True
    is_soft_preference: bool = False
    description: str
    raw_quote: str | None = None
    source_page: int | None = 1
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)


class ExtractedDocument(BaseModel):
    doc_name: str
    is_mandatory: bool = True
    notes: str | None = None
    raw_quote: str | None = None
    source_page: int | None = 1


class ExtractedScholarship(BaseModel):
    name: str
    provider: str = "Unknown Provider"
    provider_type: str = "government"
    description: str | None = None
    amount_min: float | None = None
    amount_max: float | None = None
    amount_text: str | None = None
    last_date: str | None = None
    last_date_raw: str | None = None
    apply_url: str | None = None
    application_steps: list[str] = Field(default_factory=list)
    eligibility_rules: list[ExtractedRule] = Field(default_factory=list)
    required_documents: list[ExtractedDocument] = Field(default_factory=list)
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)


# ---------- Circulars ----------
class CircularUrlRequest(BaseModel):
    url: str
    title: str | None = None


class CircularTextRequest(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    text: str = Field(min_length=20)


# ---------- Eligibility & Scholarship Output ----------
class CriterionResult(BaseModel):
    rule_id: int | None = None
    group_id: str = "default"
    field: str
    operator: str
    expected_value: Any
    student_value: Any
    outcome: Literal["pass", "fail", "unknown", "soft_miss"]
    is_mandatory: bool
    is_soft_preference: bool
    description: str
    reason: str
    raw_quote: str | None = None
    source_page: int | None = None
    confidence: float = 0.8


class DocumentOut(BaseModel):
    id: int
    doc_name: str
    is_mandatory: bool
    notes: str | None = None
    raw_quote: str | None = None
    source_page: int | None = None

    model_config = {"from_attributes": True}


class RuleOut(BaseModel):
    id: int
    group_id: str
    field: str
    operator: str
    value_json: Any
    is_mandatory: bool
    is_soft_preference: bool
    description: str
    raw_quote: str | None = None
    source_page: int | None = None
    confidence: float

    model_config = {"from_attributes": True}


class EvaluationSummary(BaseModel):
    status: Literal["eligible", "partially_eligible", "not_eligible"]
    match_score: int
    summary_reason: str
    missing_fields: list[str] = Field(default_factory=list)
    passed_count: int = 0
    failed_count: int = 0
    unknown_count: int = 0
    criteria: list[CriterionResult] = Field(default_factory=list)


class ScholarshipOut(BaseModel):
    id: int
    circular_id: int | None = None
    name: str
    provider: str
    provider_type: str
    description: str | None = None
    amount_min: float | None = None
    amount_max: float | None = None
    amount_text: str | None = None
    last_date: date | None = None
    last_date_raw: str | None = None
    days_remaining: int | None = None
    apply_url: str | None = None
    application_steps: list[str] = Field(default_factory=list)
    verification_status: str
    extraction_confidence: float
    is_active: bool
    rules: list[RuleOut] = Field(default_factory=list)
    documents: list[DocumentOut] = Field(default_factory=list)
    evaluation: EvaluationSummary | None = None


class CircularOut(BaseModel):
    id: int
    title: str
    source_type: str
    file_name: str | None = None
    source_url: str | None = None
    page_count: int
    extraction_method: str
    status: str
    error_message: str | None = None
    created_at: datetime | None = None
    scholarships: list[ScholarshipOut] = Field(default_factory=list)


# ---------- Applications & Checklist ----------
class ApplicationCreate(BaseModel):
    scholarship_id: int
    status: Literal["saved", "in_progress", "submitted", "awarded"] = "saved"
    notes: str | None = None
    reminder_enabled: bool = True


class ApplicationUpdate(BaseModel):
    status: Literal["saved", "in_progress", "submitted", "awarded"] | None = None
    notes: str | None = None
    reminder_enabled: bool | None = None


class ChecklistToggle(BaseModel):
    is_ready: bool


# ---------- Admin ----------
class ScholarshipAdminUpdate(BaseModel):
    name: str | None = None
    provider: str | None = None
    provider_type: str | None = None
    description: str | None = None
    amount_min: float | None = None
    amount_max: float | None = None
    amount_text: str | None = None
    last_date: date | None = None
    apply_url: str | None = None
    verification_status: Literal["auto_verified", "needs_review", "published"] | None = None
    is_active: bool | None = None
