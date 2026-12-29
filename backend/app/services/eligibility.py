from collections import defaultdict
from datetime import date
from typing import Any

from app.models import EligibilityRule, Scholarship, StudentProfile
from app.schemas import CriterionResult, EvaluationSummary

PROFILE_TRACKED_FIELDS = [
    ("dob", "Date of Birth"),
    ("gender", "Gender"),
    ("category", "Category"),
    ("state", "State / Domicile"),
    ("annual_family_income", "Annual Family Income"),
    ("education_level", "Education Level"),
    ("course", "Course / Stream"),
    ("year_of_study", "Year of Study"),
    ("institution_type", "Institution Type"),
    ("marks_percentage", "Marks (%)"),
]


def compute_profile_completeness(profile: StudentProfile | None) -> tuple[int, list[str]]:
    if not profile:
        return 0, [label for _, label in PROFILE_TRACKED_FIELDS]
    missing = []
    filled = 0
    for attr, label in PROFILE_TRACKED_FIELDS:
        val = getattr(profile, attr, None)
        if val is None or val == "":
            missing.append(label)
        else:
            filled += 1
    pct = round((filled / len(PROFILE_TRACKED_FIELDS)) * 100)
    return pct, missing


def _compute_age(dob: date | None, as_of: date | None = None) -> int | None:
    if not dob:
        return None
    ref = as_of or date.today()
    years = ref.year - dob.year - ((ref.month, ref.day) < (dob.month, dob.day))
    return max(years, 0)


def _get_student_value(
    profile: StudentProfile | None, field: str, ref_date: date | None
) -> Any:
    if not profile:
        return None
    if field == "age":
        return _compute_age(profile.dob, ref_date)
    raw = getattr(profile, field, None)
    if raw is None:
        return None
    if field in ("annual_family_income", "marks_percentage"):
        return float(raw)
    return raw


def _norm_str(val: Any) -> str:
    return str(val).strip().lower()


def _format_val(field: str, val: Any) -> str:
    if val is None:
        return "Not provided"
    if field == "annual_family_income":
        if isinstance(val, (int, float)):
            return f"₹{int(val):,}"
        if isinstance(val, list) and len(val) == 2:
            return f"₹{int(val[0]):,} – ₹{int(val[1]):,}"
    if field == "marks_percentage" and isinstance(val, (int, float)):
        return f"{val:g}%"
    if isinstance(val, bool):
        return "Yes" if val else "No"
    if isinstance(val, list):
        return ", ".join(str(x) for x in val)
    return str(val)


def _evaluate_operator(operator: str, actual: Any, expected: Any) -> bool | None:
    """Returns True (pass), False (fail), or None (cannot evaluate deterministically)."""
    op = operator.strip().lower()

    if op == "custom":
        return None

    try:
        if op == "<=":
            return float(actual) <= float(expected)
        if op == ">=":
            return float(actual) >= float(expected)
        if op == "<":
            return float(actual) < float(expected)
        if op == ">":
            return float(actual) > float(expected)
        if op == "between":
            if isinstance(expected, list) and len(expected) == 2:
                return float(expected[0]) <= float(actual) <= float(expected[1])
            return None
        if op == "==":
            if isinstance(expected, bool) or isinstance(actual, bool):
                exp_bool = expected if isinstance(expected, bool) else _norm_str(expected) in ("true", "yes", "1")
                return bool(actual) == exp_bool
            try:
                return float(actual) == float(expected)
            except (TypeError, ValueError):
                return _norm_str(actual) == _norm_str(expected)
        if op == "!=":
            return _norm_str(actual) != _norm_str(expected)
        if op == "in":
            exp_list = expected if isinstance(expected, list) else [expected]
            norm_actual = _norm_str(actual)
            for item in exp_list:
                norm_item = _norm_str(item)
                if norm_item in ("all", "any") or norm_actual == norm_item:
                    return True
                # Friendly substring match for course/degree names (e.g., "B.Tech" vs "B.Tech CSE")
                if len(norm_item) >= 3 and (norm_item in norm_actual or norm_actual in norm_item):
                    return True
            return False
        if op == "not_in":
            exp_list = expected if isinstance(expected, list) else [expected]
            return _norm_str(actual) not in {_norm_str(x) for x in exp_list}
        if op == "contains":
            return _norm_str(expected) in _norm_str(actual)
    except (TypeError, ValueError):
        return None

    return None


def evaluate_rule(
    rule: EligibilityRule, profile: StudentProfile | None, ref_date: date | None
) -> CriterionResult:
    field = rule.field
    expected = rule.value_json
    actual = _get_student_value(profile, field, ref_date)

    if rule.operator == "custom" or field == "custom":
        return CriterionResult(
            rule_id=rule.id,
            group_id=rule.group_id,
            field=field,
            operator=rule.operator,
            expected_value=expected,
            student_value=actual,
            outcome="unknown",
            is_mandatory=rule.is_mandatory,
            is_soft_preference=rule.is_soft_preference,
            description=rule.description,
            reason="Qualitative requirement — please confirm manually against the circular quote.",
            raw_quote=rule.raw_quote,
            source_page=rule.source_page,
            confidence=float(rule.confidence),
        )

    if actual is None or actual == "":
        return CriterionResult(
            rule_id=rule.id,
            group_id=rule.group_id,
            field=field,
            operator=rule.operator,
            expected_value=expected,
            student_value=None,
            outcome="unknown",
            is_mandatory=rule.is_mandatory,
            is_soft_preference=rule.is_soft_preference,
            description=rule.description,
            reason=f"Missing your '{field.replace('_', ' ')}' in profile.",
            raw_quote=rule.raw_quote,
            source_page=rule.source_page,
            confidence=float(rule.confidence),
        )

    result = _evaluate_operator(rule.operator, actual, expected)
    act_str = _format_val(field, actual)
    exp_str = _format_val(field, expected)

    if result is True:
        outcome = "pass"
        reason = f"Matched: your value ({act_str}) satisfies requirement ({rule.operator} {exp_str})."
    elif result is False:
        if rule.is_soft_preference or not rule.is_mandatory:
            outcome = "soft_miss"
            reason = f"Preference not met: your value ({act_str}) vs preferred ({exp_str}). Still consider applying."
        else:
            outcome = "fail"
            reason = f"Not met: your value ({act_str}) does not satisfy required ({rule.operator} {exp_str})."
    else:
        outcome = "unknown"
        reason = "Could not compare automatically — please verify in the original circular."

    return CriterionResult(
        rule_id=rule.id,
        group_id=rule.group_id,
        field=field,
        operator=rule.operator,
        expected_value=expected,
        student_value=actual,
        outcome=outcome,
        is_mandatory=rule.is_mandatory,
        is_soft_preference=rule.is_soft_preference,
        description=rule.description,
        reason=reason,
        raw_quote=rule.raw_quote,
        source_page=rule.source_page,
        confidence=float(rule.confidence),
    )


def evaluate_scholarship(
    scholarship: Scholarship, profile: StudentProfile | None
) -> EvaluationSummary:
    rules = scholarship.rules or []
    ref_date = scholarship.last_date if scholarship.last_date and scholarship.last_date >= date.today() else date.today()

    if not rules:
        return EvaluationSummary(
            status="partially_eligible",
            match_score=50,
            summary_reason="No structured rules extracted yet — review the circular details manually.",
            missing_fields=[],
            passed_count=0,
            failed_count=0,
            unknown_count=0,
            criteria=[],
        )

    criteria = [evaluate_rule(r, profile, ref_date) for r in rules]

    # Group OR-alternative rules (any group_id starting with "or_")
    or_groups: dict[str, list[CriterionResult]] = defaultdict(list)
    mandatory_hard_fails: list[CriterionResult] = []
    unknowns: list[CriterionResult] = []
    soft_misses: list[CriterionResult] = []
    missing_fields: list[str] = []

    for c in criteria:
        if c.outcome == "unknown" and c.student_value is None and c.field != "custom":
            label = c.field.replace("_", " ").title()
            if label not in missing_fields:
                missing_fields.append(label)

        if c.group_id.startswith("or_"):
            or_groups[c.group_id].append(c)
        else:
            if c.outcome == "fail" and c.is_mandatory:
                mandatory_hard_fails.append(c)
            elif c.outcome == "unknown":
                unknowns.append(c)
            elif c.outcome == "soft_miss":
                soft_misses.append(c)

    # Evaluate OR groups: passes if at least one rule in group passed
    for grp_items in or_groups.values():
        if any(item.outcome == "pass" for item in grp_items):
            continue
        if any(item.outcome == "unknown" for item in grp_items):
            unknowns.extend([i for i in grp_items if i.outcome == "unknown"])
        else:
            mandatory_hard_fails.append(grp_items[0])

    passed_count = sum(1 for c in criteria if c.outcome == "pass")
    failed_count = sum(1 for c in criteria if c.outcome == "fail")
    unknown_count = sum(1 for c in criteria if c.outcome == "unknown")
    total = len(criteria)

    match_score = round((passed_count / total) * 100) if total else 0

    if mandatory_hard_fails:
        status = "not_eligible"
        reasons = "; ".join(f.description for f in mandatory_hard_fails[:2])
        extra = f" (+{len(mandatory_hard_fails) - 2} more)" if len(mandatory_hard_fails) > 2 else ""
        summary = f"Not eligible because mandatory criteria were not met: {reasons}{extra}."
    elif unknowns or soft_misses:
        status = "partially_eligible"
        parts = []
        if missing_fields:
            parts.append(f"complete {', '.join(missing_fields[:3])}")
        if any(u.field == "custom" for u in unknowns):
            parts.append("verify qualitative condition(s)")
        if soft_misses:
            parts.append(f"{len(soft_misses)} preference criterion(a) not met")
        detail = " and ".join(parts) if parts else "manual confirmation needed"
        summary = f"Partially eligible ({passed_count}/{total} matched) — {detail}."
    else:
        status = "eligible"
        match_score = 100
        summary = f"Eligible! You satisfy all {passed_count} extracted eligibility criteria."

    return EvaluationSummary(
        status=status,
        match_score=match_score,
        summary_reason=summary,
        missing_fields=missing_fields,
        passed_count=passed_count,
        failed_count=failed_count,
        unknown_count=unknown_count,
        criteria=criteria,
    )
