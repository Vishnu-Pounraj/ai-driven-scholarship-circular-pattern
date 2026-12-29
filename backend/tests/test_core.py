from datetime import date, timedelta

from app.models import EligibilityRule, Scholarship, StudentProfile
from app.security import hash_password, verify_password
from app.services.eligibility import compute_profile_completeness, evaluate_scholarship
from app.services.extractor import (
    _extract_with_fallback_nlp,
    parse_flexible_date,
    parse_inr_amount,
)


def _sample_profile(**overrides) -> StudentProfile:
    defaults = dict(
        dob=date(2005, 6, 1),
        gender="Female",
        category="OBC",
        state="Karnataka",
        disability_status=False,
        annual_family_income=200000,
        education_level="UG",
        course="B.Tech Computer Science",
        year_of_study=2,
        institution_type="govt",
        marks_percentage=78.5,
        hosteller=True,
        is_first_gen=False,
    )
    defaults.update(overrides)
    return StudentProfile(**defaults)


def _rule(field, op, value, mandatory=True, soft=False, group_id="default"):
    return EligibilityRule(
        field=field,
        operator=op,
        value_json=value,
        is_mandatory=mandatory,
        is_soft_preference=soft,
        group_id=group_id,
        description=f"{field} {op} {value}",
        confidence=0.95,
    )


def test_parse_inr_amount():
    assert parse_inr_amount("Rs. 2.5 Lakh") == 250000.0
    assert parse_inr_amount("₹50,000 per annum") == 50000.0
    assert parse_inr_amount("1.5 crore") == 15000000.0
    assert parse_inr_amount("12k") == 12000.0
    assert parse_inr_amount(None) is None


def test_parse_flexible_date():
    assert parse_flexible_date("2027-03-31") == date(2027, 3, 31)
    assert parse_flexible_date("31/03/2027") == date(2027, 3, 31)
    assert parse_flexible_date("31st March 2027") == date(2027, 3, 31)
    assert parse_flexible_date("March 31, 2027") == date(2027, 3, 31)
    assert parse_flexible_date("invalid") is None


def test_password_hashing():
    hashed = hash_password("secret123")
    assert hashed != "secret123"
    assert verify_password("secret123", hashed) is True
    assert verify_password("wrongpass", hashed) is False


def test_eligibility_eligible():
    sch = Scholarship(
        name="Merit Test",
        last_date=date.today() + timedelta(days=20),
        rules=[
            _rule("annual_family_income", "<=", 250000),
            _rule("marks_percentage", ">=", 60),
            _rule("course", "in", ["B.Tech", "B.E"]),
            _rule("age", "<=", 25),
        ],
    )
    res = evaluate_scholarship(sch, _sample_profile())
    assert res.status == "eligible"
    assert res.match_score == 100
    assert res.failed_count == 0


def test_eligibility_boundary_fail():
    sch = Scholarship(
        name="Income Strict Test",
        rules=[
            _rule("annual_family_income", "<=", 250000),
            _rule("marks_percentage", ">=", 60),
        ],
    )
    res_pass = evaluate_scholarship(sch, _sample_profile(annual_family_income=250000))
    res_fail = evaluate_scholarship(sch, _sample_profile(annual_family_income=250001))
    assert res_pass.status == "eligible"
    assert res_fail.status == "not_eligible"
    assert res_fail.failed_count == 1


def test_eligibility_partially_eligible_missing_field():
    sch = Scholarship(
        name="Missing Field Test",
        rules=[
            _rule("annual_family_income", "<=", 250000),
            _rule("state", "==", "Karnataka"),
        ],
    )
    res = evaluate_scholarship(sch, _sample_profile(state=None))
    assert res.status == "partially_eligible"
    assert "State" in res.missing_fields


def test_eligibility_soft_preference():
    sch = Scholarship(
        name="Soft Preference Test",
        rules=[
            _rule("marks_percentage", ">=", 60),
            _rule("is_first_gen", "==", True, mandatory=False, soft=True),
        ],
    )
    res = evaluate_scholarship(sch, _sample_profile(is_first_gen=False))
    assert res.status == "partially_eligible"


def test_eligibility_or_group():
    sch = Scholarship(
        name="OR Group Test",
        rules=[
            _rule("category", "==", "SC", group_id="or_elig"),
            _rule("disability_status", "==", True, group_id="or_elig"),
        ],
    )
    res_pass = evaluate_scholarship(sch, _sample_profile(category="General", disability_status=True))
    res_fail = evaluate_scholarship(sch, _sample_profile(category="General", disability_status=False))
    assert res_pass.status == "eligible"
    assert res_fail.status == "not_eligible"


def test_profile_completeness():
    pct, missing = compute_profile_completeness(_sample_profile())
    assert pct == 100
    assert missing == []


def test_fallback_nlp_extractor():
    sample = """
    Department of Higher Education
    State Merit Scholarship 2027
    Scholarship Amount: Rs. 40,000 per annum
    Annual family income must not exceed Rs. 3 Lakh.
    Candidates must have at least 65% marks in qualifying exam.
    Age must not exceed 24 years.
    Open to SC, ST, OBC students.
    Required documents: Income Certificate, Marksheet, Aadhaar Card, Bank Passbook.
    Last Date: 31/03/2027
    Apply at https://scholarships.gov.in
    """
    items = _extract_with_fallback_nlp(sample)
    assert len(items) == 1
    sch = items[0]
    assert sch.amount_max == 40000.0
    assert sch.last_date == "2027-03-31"
    assert sch.apply_url == "https://scholarships.gov.in"
    fields = {r.field for r in sch.eligibility_rules}
    assert "annual_family_income" in fields
    assert "marks_percentage" in fields
    assert "age" in fields
    assert len(sch.required_documents) >= 3


def test_fallback_deadline_skips_closing_date_prose():
    with open("sample_circulars/sample_scholarship_circular.txt", encoding="utf-8") as fh:
        sample = fh.read()
    items = _extract_with_fallback_nlp(sample, title_hint="CM STEM Scholarship")
    assert len(items) == 1
    assert items[0].last_date == "2027-03-31"
    assert items[0].amount_max == 45000.0


def test_corrupted_pdf_raises_value_error():
    import pytest
    from app.services.parser import extract_text_from_pdf

    with pytest.raises(ValueError, match="Invalid or corrupted PDF"):
        extract_text_from_pdf(b"not a real pdf")
    with pytest.raises(ValueError, match="empty"):
        extract_text_from_pdf(b"")
