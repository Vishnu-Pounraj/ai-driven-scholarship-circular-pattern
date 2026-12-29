from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

LongTextType = Text().with_variant(LONGTEXT, "mysql")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(190), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(
        Enum("student", "admin", name="user_role"),
        default="student",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    profile: Mapped["StudentProfile | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    applications: Mapped[list["StudentApplication"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    notifications: Mapped[list["Notification"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    dob: Mapped[date | None] = mapped_column(Date, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(32), nullable=True)
    category: Mapped[str | None] = mapped_column(String(40), nullable=True)
    state: Mapped[str | None] = mapped_column(String(80), nullable=True)
    disability_status: Mapped[bool | None] = mapped_column(Boolean, default=False)
    annual_family_income: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    education_level: Mapped[str | None] = mapped_column(String(50), nullable=True)
    course: Mapped[str | None] = mapped_column(String(120), nullable=True)
    year_of_study: Mapped[int | None] = mapped_column(Integer, nullable=True)
    institution_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    marks_percentage: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    hosteller: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    is_first_gen: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="profile")


class Circular(Base):
    __tablename__ = "circulars"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uploaded_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(
        Enum("pdf", "url", "text", name="circular_source_type"),
        default="pdf",
        nullable=False,
    )
    file_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    raw_text: Mapped[str] = mapped_column(LongTextType, nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    extraction_method: Mapped[str] = mapped_column(String(40), default="groq", nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("processed", "needs_review", "published", "failed", name="circular_status"),
        default="processed",
        nullable=False,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    scholarships: Mapped[list["Scholarship"]] = relationship(
        back_populates="circular", cascade="all, delete-orphan"
    )


class Scholarship(Base):
    __tablename__ = "scholarships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    circular_id: Mapped[int | None] = mapped_column(
        ForeignKey("circulars.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    provider: Mapped[str] = mapped_column(String(255), default="Unknown Provider")
    provider_type: Mapped[str] = mapped_column(String(50), default="government")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    amount_min: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    amount_max: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    amount_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    last_date_raw: Mapped[str | None] = mapped_column(String(120), nullable=True)
    apply_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    application_steps: Mapped[list | None] = mapped_column(JSON, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        Enum("auto_verified", "needs_review", "published", name="verification_status"),
        default="published",
        nullable=False,
    )
    extraction_confidence: Mapped[float] = mapped_column(Numeric(4, 3), default=0.8)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    circular: Mapped["Circular | None"] = relationship(back_populates="scholarships")
    rules: Mapped[list["EligibilityRule"]] = relationship(
        back_populates="scholarship", cascade="all, delete-orphan"
    )
    documents: Mapped[list["RequiredDocument"]] = relationship(
        back_populates="scholarship", cascade="all, delete-orphan"
    )
    applications: Mapped[list["StudentApplication"]] = relationship(
        back_populates="scholarship", cascade="all, delete-orphan"
    )


class EligibilityRule(Base):
    __tablename__ = "eligibility_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scholarship_id: Mapped[int] = mapped_column(
        ForeignKey("scholarships.id", ondelete="CASCADE"), nullable=False
    )
    group_id: Mapped[str] = mapped_column(String(40), default="default", nullable=False)
    field: Mapped[str] = mapped_column(String(80), nullable=False)
    operator: Mapped[str] = mapped_column(String(30), nullable=False)
    value_json: Mapped[object] = mapped_column(JSON, nullable=False)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_soft_preference: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    raw_quote: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    confidence: Mapped[float] = mapped_column(Numeric(4, 3), default=0.8)

    scholarship: Mapped["Scholarship"] = relationship(back_populates="rules")


class RequiredDocument(Base):
    __tablename__ = "required_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scholarship_id: Mapped[int] = mapped_column(
        ForeignKey("scholarships.id", ondelete="CASCADE"), nullable=False
    )
    doc_name: Mapped[str] = mapped_column(String(200), nullable=False)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(String(400), nullable=True)
    raw_quote: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)

    scholarship: Mapped["Scholarship"] = relationship(back_populates="documents")


class StudentApplication(Base):
    __tablename__ = "student_applications"
    __table_args__ = (UniqueConstraint("user_id", "scholarship_id", name="uq_user_scholarship"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    scholarship_id: Mapped[int] = mapped_column(
        ForeignKey("scholarships.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        Enum("saved", "in_progress", "submitted", "awarded", name="application_status"),
        default="saved",
        nullable=False,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reminder_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="applications")
    scholarship: Mapped["Scholarship"] = relationship(back_populates="applications")
    checklist_items: Mapped[list["ChecklistProgress"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )


class ChecklistProgress(Base):
    __tablename__ = "checklist_progress"
    __table_args__ = (UniqueConstraint("application_id", "document_id", name="uq_app_doc"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("student_applications.id", ondelete="CASCADE"), nullable=False
    )
    document_id: Mapped[int] = mapped_column(
        ForeignKey("required_documents.id", ondelete="CASCADE"), nullable=False
    )
    is_ready: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    checked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    application: Mapped["StudentApplication"] = relationship(back_populates="checklist_items")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    scholarship_id: Mapped[int | None] = mapped_column(
        ForeignKey("scholarships.id", ondelete="SET NULL"), nullable=True
    )
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship(back_populates="notifications")
