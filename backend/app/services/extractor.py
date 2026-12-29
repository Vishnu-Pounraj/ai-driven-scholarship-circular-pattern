import json
import re
from datetime import date, datetime
from typing import Any

import httpx

from app.config import settings
from app.schemas import ExtractedDocument, ExtractedRule, ExtractedScholarship

CANONICAL_FIELDS = [
    "annual_family_income",
    "marks_percentage",
    "category",
    "education_level",
    "course",
    "year_of_study",
    "gender",
    "state",
    "age",
    "disability_status",
    "institution_type",
    "hosteller",
    "is_first_gen",
    "custom",
]

ALLOWED_OPERATORS = {
    "<=",
    ">=",
    "<",
    ">",
    "==",
    "!=",
    "in",
    "not_in",
    "between",
    "contains",
    "custom",
}

FIELD_ALIASES = {
    "income": "annual_family_income",
    "family_income": "annual_family_income",
    "parental_income": "annual_family_income",
    "marks": "marks_percentage",
    "percentage": "marks_percentage",
    "min_marks": "marks_percentage",
    "caste": "category",
    "social_category": "category",
    "level": "education_level",
    "degree": "education_level",
    "program": "course",
    "branch": "course",
    "year": "year_of_study",
    "domicile": "state",
    "domicile_state": "state",
    "disability": "disability_status",
    "pwd": "disability_status",
    "institution": "institution_type",
    "college_type": "institution_type",
    "first_generation": "is_first_gen",
}

MONTH_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

SYSTEM_PROMPT = """You are an expert Scholarship Circular Parser.
Extract ALL scholarships announced in the circular text into strict JSON.
Never invent facts. If a value is not mentioned, use null.

Return a JSON object with this exact shape:
{
  "scholarships": [
    {
      "name": "Official scholarship name",
      "provider": "Organization or ministry name",
      "provider_type": "govt_central | govt_state | private | ngo | university",
      "description": "Concise 1-2 sentence summary",
      "amount_min": 50000,
      "amount_max": 50000,
      "amount_text": "₹50,000 per annum",
      "last_date": "YYYY-MM-DD or null",
      "last_date_raw": "Exact deadline string from circular or null",
      "apply_url": "Official application URL or null",
      "application_steps": ["Step 1...", "Step 2..."],
      "confidence": 0.92,
      "eligibility_rules": [
        {
          "group_id": "default",
          "field": "annual_family_income | marks_percentage | category | education_level | course | year_of_study | gender | state | age | disability_status | institution_type | hosteller | is_first_gen | custom",
          "operator": "<= | >= | < | > | == | != | in | not_in | between | contains | custom",
          "value": "number, string, boolean, or array (e.g. 250000, [\"SC\",\"ST\"], [18,25])",
          "is_mandatory": true,
          "is_soft_preference": false,
          "description": "Short human-readable requirement",
          "raw_quote": "Verbatim quote from circular",
          "source_page": 1,
          "confidence": 0.95
        }
      ],
      "required_documents": [
        {
          "doc_name": "Document name",
          "is_mandatory": true,
          "notes": "Issuing authority or format tip",
          "raw_quote": "Verbatim quote if available",
          "source_page": 1
        }
      ]
    }
  ]
}

Rules:
- Convert Lakh/Crore to exact INR numbers (e.g. "2.5 Lakh" -> 250000).
- Convert percentages to plain numbers (e.g. "60%" -> 60).
- For age limits like "not exceeding 25 years", use field="age", operator="<=", value=25.
- For Indian dates like 31/03/2027, interpret as DD/MM/YYYY -> "2027-03-31".
- For "preference given to" or soft criteria, set is_mandatory=false, is_soft_preference=true.
- Include EVERY mandatory eligibility rule and required document mentioned.
- Only return valid JSON."""


def parse_inr_amount(raw: str | int | float | None) -> float | None:
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    s = str(raw).lower().replace(",", "").replace("₹", "").replace("rs.", "").replace("rs", "").replace("inr", "").strip()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(crore|cr|lakh|lac|lakhs|lacs|k|thousand)?", s)
    if not m:
        return None
    num = float(m.group(1))
    unit = m.group(2) or ""
    if unit in ("crore", "cr"):
        return num * 10_000_000
    if unit in ("lakh", "lac", "lakhs", "lacs"):
        return num * 100_000
    if unit in ("k", "thousand"):
        return num * 1_000
    return num


def parse_flexible_date(raw: str | None) -> date | None:
    if not raw:
        return None
    s = str(raw).strip()
    # ISO YYYY-MM-DD
    m = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    # DD/MM/YYYY or DD-MM-YYYY
    m = re.search(r"\b(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})\b", s)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            return date(y, mo, d)
        except ValueError:
            try:
                return date(y, d, mo)
            except ValueError:
                pass
    # "31st March 2027" or "31 Mar, 2027"
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+),?\s+(\d{4})\b", s)
    if m:
        d = int(m.group(1))
        mo = MONTH_MAP.get(m.group(2).lower())
        y = int(m.group(3))
        if mo:
            try:
                return date(y, mo, d)
            except ValueError:
                pass
    # "March 31, 2027"
    m = re.search(r"\b([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b", s)
    if m:
        mo = MONTH_MAP.get(m.group(1).lower())
        d = int(m.group(2))
        y = int(m.group(3))
        if mo:
            try:
                return date(y, mo, d)
            except ValueError:
                pass
    return None


def _normalize_scholarship(item: dict[str, Any]) -> ExtractedScholarship:
    amount_min = parse_inr_amount(item.get("amount_min"))
    amount_max = parse_inr_amount(item.get("amount_max"))
    if amount_min is None and amount_max is None and item.get("amount_text"):
        amt = parse_inr_amount(item.get("amount_text"))
        if amt:
            amount_min = amount_max = amt

    parsed_date = parse_flexible_date(item.get("last_date")) or parse_flexible_date(
        item.get("last_date_raw")
    )

    norm_rules: list[ExtractedRule] = []
    for raw_rule in item.get("eligibility_rules") or []:
        if not isinstance(raw_rule, dict):
            continue
        field = str(raw_rule.get("field") or "custom").strip().lower().replace(" ", "_")
        field = FIELD_ALIASES.get(field, field)
        if field not in CANONICAL_FIELDS:
            field = "custom"

        op = str(raw_rule.get("operator") or "custom").strip().lower()
        if op not in ALLOWED_OPERATORS:
            op = "custom"

        value = raw_rule.get("value")
        if field == "annual_family_income" and isinstance(value, str):
            parsed = parse_inr_amount(value)
            if parsed is not None:
                value = parsed
        elif field == "marks_percentage" and isinstance(value, str):
            m = re.search(r"\d+(?:\.\d+)?", value)
            if m:
                value = float(m.group(0))
        elif field == "age" and isinstance(value, str):
            m = re.search(r"\d+", value)
            if m:
                value = int(m.group(0))

        conf = float(raw_rule.get("confidence", 0.8) or 0.8)
        conf = max(0.0, min(1.0, conf))

        norm_rules.append(
            ExtractedRule(
                group_id=str(raw_rule.get("group_id") or "default"),
                field=field,
                operator=op,
                value=value,
                is_mandatory=bool(raw_rule.get("is_mandatory", True)),
                is_soft_preference=bool(raw_rule.get("is_soft_preference", False)),
                description=str(raw_rule.get("description") or f"{field} {op} {value}")[:490],
                raw_quote=raw_rule.get("raw_quote"),
                source_page=int(raw_rule.get("source_page") or 1),
                confidence=conf,
            )
        )

    norm_docs: list[ExtractedDocument] = []
    for raw_doc in item.get("required_documents") or []:
        if isinstance(raw_doc, str):
            raw_doc = {"doc_name": raw_doc}
        if not isinstance(raw_doc, dict) or not raw_doc.get("doc_name"):
            continue
        norm_docs.append(
            ExtractedDocument(
                doc_name=str(raw_doc["doc_name"])[:195],
                is_mandatory=bool(raw_doc.get("is_mandatory", True)),
                notes=(str(raw_doc["notes"])[:390] if raw_doc.get("notes") else None),
                raw_quote=raw_doc.get("raw_quote"),
                source_page=int(raw_doc.get("source_page") or 1),
            )
        )

    overall_conf = float(item.get("confidence", 0.8) or 0.8)
    overall_conf = max(0.0, min(1.0, overall_conf))

    return ExtractedScholarship(
        name=str(item.get("name") or "Untitled Scholarship")[:250],
        provider=str(item.get("provider") or "Unknown Provider")[:250],
        provider_type=str(item.get("provider_type") or "government")[:48],
        description=item.get("description"),
        amount_min=amount_min,
        amount_max=amount_max,
        amount_text=str(item.get("amount_text"))[:250] if item.get("amount_text") else None,
        last_date=parsed_date.isoformat() if parsed_date else None,
        last_date_raw=str(item.get("last_date_raw"))[:115] if item.get("last_date_raw") else None,
        apply_url=item.get("apply_url"),
        application_steps=[str(s) for s in (item.get("application_steps") or []) if s][:10],
        eligibility_rules=norm_rules,
        required_documents=norm_docs,
        confidence=overall_conf,
    )


def _extract_with_groq(text: str, title_hint: str | None = None) -> list[ExtractedScholarship]:
    trimmed = text[:28_000]  # Keep within comfortable prompt limits
    user_prompt = f"Document Title Hint: {title_hint or 'N/A'}\n\nCircular Text:\n{trimmed}"

    payload = {
        "model": settings.GROQ_MODEL,
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }
    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    with httpx.Client(timeout=45.0) as client:
        response = client.post(GROQ_URL, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()

    content = data["choices"][0]["message"]["content"]
    parsed = json.loads(content)
    items = parsed.get("scholarships") or []
    if not items and isinstance(parsed, dict) and parsed.get("name"):
        items = [parsed]
    return [_normalize_scholarship(item) for item in items if isinstance(item, dict)]


def _extract_with_fallback_nlp(text: str, title_hint: str | None = None) -> list[ExtractedScholarship]:
    """Lightweight regex/keyword fallback parser when GROQ_API_KEY is not configured."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("[PAGE")]
    name = title_hint or (lines[0][:120] if lines else "Parsed Scholarship")
    for ln in lines[:8]:
        if re.search(r"scholarship|fellowship|grant|yojana", ln, re.I) and len(ln) <= 140:
            name = ln
            break

    # Provider detection
    provider = "Organization / Department"
    for ln in lines[:12]:
        if re.search(r"ministry|department|foundation|trust|government|university|council", ln, re.I):
            provider = ln[:120]
            break

    # Amount detection
    amount_min = amount_max = None
    amount_text = None
    amt_match = re.search(
        r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?\s*(?:lakh|lac|lakhs|crore|thousand|k)?)(?:\s*(?:per\s+annum|per\s+year|p\.a\.|/\s*year|per\s+month))?",
        text,
        re.I,
    )
    if amt_match:
        amount_text = amt_match.group(0).strip()
        val = parse_inr_amount(amt_match.group(1))
        if val:
            amount_min = amount_max = val

    # Deadline detection: iterate all deadline-related lines and pick the first valid date
    last_date_raw = None
    last_date = None
    for dl_match in re.finditer(
        r"(?:last\s+date|deadline|closing\s+date|apply\s+before|submit\s+by)[^\n]{0,45}[:\-]\s*([^\n]{4,45})",
        text,
        re.I,
    ):
        candidate_raw = dl_match.group(1).strip().rstrip(".")
        candidate_date = parse_flexible_date(candidate_raw)
        if candidate_date:
            last_date_raw = candidate_raw
            last_date = candidate_date
            break
    if not last_date:
        # Broader fallback when there is no colon/dash after the keyword
        for dl_match in re.finditer(
            r"(?:last\s+date|deadline|closing\s+date|apply\s+before|submit\s+by)[^\n]{0,60}",
            text,
            re.I,
        ):
            snippet = dl_match.group(0).strip()
            candidate_date = parse_flexible_date(snippet)
            if candidate_date:
                last_date_raw = snippet.rstrip(".")[:115]
                last_date = candidate_date
                break

    # URL detection
    url_match = re.search(r"https?://[^\s)\]>]+", text)
    apply_url = url_match.group(0).rstrip(".,;") if url_match else None

    # Rules extraction
    rules: list[ExtractedRule] = []
    inc_match = re.search(
        r"(?:annual\s+)?(?:family\s+|parental\s+)?income[^.\n]{0,60}?(?:not\s+exceed|below|less\s+than|up\s+to|<=|within)\s*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?\s*(?:lakh|lac|lakhs|crore|k|thousand)?)",
        text,
        re.I,
    )
    if inc_match:
        inc_val = parse_inr_amount(inc_match.group(1))
        if inc_val:
            rules.append(
                ExtractedRule(
                    field="annual_family_income",
                    operator="<=",
                    value=inc_val,
                    description=f"Annual family income must not exceed ₹{int(inc_val):,}",
                    raw_quote=inc_match.group(0).strip(),
                    source_page=1,
                    confidence=0.72,
                )
            )

    marks_match = re.search(
        r"(?:minimum|at\s+least|not\s+less\s+than|>=)\s*(\d{2}(?:\.\d+)?)\s*%?\s*(?:marks|percentage|score)",
        text,
        re.I,
    )
    if not marks_match:
        marks_match = re.search(r"(\d{2}(?:\.\d+)?)\s*%\s*(?:or\s+above|marks|minimum)", text, re.I)
    if marks_match:
        marks_val = float(marks_match.group(1))
        if 30 <= marks_val <= 100:
            rules.append(
                ExtractedRule(
                    field="marks_percentage",
                    operator=">=",
                    value=marks_val,
                    description=f"Minimum {marks_val:g}% marks in qualifying examination",
                    raw_quote=marks_match.group(0).strip(),
                    source_page=1,
                    confidence=0.72,
                )
            )

    age_match = re.search(
        r"age[^.\n]{0,40}?(?:not\s+exceed|below|less\s+than|under|maximum|up\s+to)\s*(\d{2})\s*years",
        text,
        re.I,
    )
    if age_match:
        age_val = int(age_match.group(1))
        rules.append(
            ExtractedRule(
                field="age",
                operator="<=",
                value=age_val,
                description=f"Applicant age must be {age_val} years or below",
                raw_quote=age_match.group(0).strip(),
                source_page=1,
                confidence=0.7,
            )
        )

    cats = [c for c in ["SC", "ST", "OBC", "EWS", "Minority", "General"] if re.search(rf"\b{c}\b", text)]
    if cats and len(cats) < 5:
        rules.append(
            ExtractedRule(
                field="category",
                operator="in",
                value=cats,
                description=f"Eligible categories: {', '.join(cats)}",
                raw_quote=f"Detected category keywords: {', '.join(cats)}",
                source_page=1,
                confidence=0.62,
            )
        )

    if re.search(r"\b(female|girls|women)\s+students?\s+only\b|\bonly\s+for\s+(girls|women|female)\b", text, re.I):
        rules.append(
            ExtractedRule(
                field="gender",
                operator="==",
                value="Female",
                description="Open exclusively to female students",
                raw_quote="Restricted to female students",
                source_page=1,
                confidence=0.7,
            )
        )

    # Required documents detection
    doc_keywords = [
        "Income Certificate",
        "Caste Certificate",
        "Marksheet",
        "Aadhaar Card",
        "Bank Passbook",
        "Bonafide Certificate",
        "Domicile Certificate",
        "Fee Receipt",
        "Passport Size Photograph",
        "Disability Certificate",
    ]
    docs: list[ExtractedDocument] = []
    for dk in doc_keywords:
        short = dk.split()[0]
        if re.search(rf"\b{re.escape(short)}\b", text, re.I):
            docs.append(ExtractedDocument(doc_name=dk, is_mandatory=True, source_page=1))

    steps = [
        "Review all eligibility requirements and verify against the original circular.",
        "Collect scanned copies of the required documents listed below.",
        "Submit the application through the official portal before the last date.",
        "Save the acknowledgement receipt and track status regularly.",
    ]

    return [
        ExtractedScholarship(
            name=name,
            provider=provider,
            provider_type="private" if "foundation" in provider.lower() or "trust" in provider.lower() else "government",
            description="Extracted using lightweight fallback parser. Configure GROQ_API_KEY in backend/.env for full AI extraction.",
            amount_min=amount_min,
            amount_max=amount_max,
            amount_text=amount_text,
            last_date=last_date.isoformat() if last_date else None,
            last_date_raw=last_date_raw,
            apply_url=apply_url,
            application_steps=steps,
            eligibility_rules=rules,
            required_documents=docs,
            confidence=0.65,
        )
    ]


def extract_scholarships_from_text(
    text: str, title_hint: str | None = None
) -> tuple[list[ExtractedScholarship], str]:
    """
    Use Groq API when GROQ_API_KEY is configured; otherwise fall back to the
    lightweight built-in regex/keyword parser so the app works immediately.
    Returns (scholarships, extraction_method).
    """
    if settings.GROQ_API_KEY:
        try:
            results = _extract_with_groq(text, title_hint)
            if results:
                return results, "groq"
        except Exception as exc:
            fallback = _extract_with_fallback_nlp(text, title_hint)
            # Re-raise only if fallback also finds nothing
            if not fallback:
                raise RuntimeError(f"Groq extraction failed: {exc}") from exc
            return fallback, f"fallback_nlp (groq_error: {type(exc).__name__})"

    return _extract_with_fallback_nlp(text, title_hint), "fallback_nlp"
