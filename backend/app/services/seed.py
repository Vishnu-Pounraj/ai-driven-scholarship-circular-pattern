from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models import (
    Circular,
    EligibilityRule,
    RequiredDocument,
    Scholarship,
    StudentProfile,
    User,
)
from app.security import hash_password


def seed_initial_data(db: Session) -> dict:
    """Seed realistic sample scholarships and demo accounts if the database is empty."""
    created_counts = {"users": 0, "scholarships": 0}

    # Demo Admin
    if not db.query(User).filter(User.email == "admin@scholarpulse.local").first():
        admin = User(
            full_name="System Admin",
            email="admin@scholarpulse.local",
            password_hash=hash_password("admin123"),
            role="admin",
        )
        db.add(admin)
        created_counts["users"] += 1

    # Demo Student
    if not db.query(User).filter(User.email == "student@scholarpulse.local").first():
        student = User(
            full_name="Aarav Sharma",
            email="student@scholarpulse.local",
            password_hash=hash_password("student123"),
            role="student",
        )
        db.add(student)
        db.flush()
        db.add(
            StudentProfile(
                user_id=student.id,
                dob=date(2005, 5, 14),
                gender="Male",
                category="OBC",
                state="Karnataka",
                disability_status=False,
                annual_family_income=210000,
                education_level="UG",
                course="B.Tech Computer Science",
                year_of_study=2,
                institution_type="govt",
                marks_percentage=78.5,
                hosteller=True,
                is_first_gen=False,
            )
        )
        created_counts["users"] += 1

    db.commit()

    if db.query(Scholarship).count() > 0:
        return created_counts

    today = date.today()
    samples = [
        {
            "title": "National Post-Matric Merit Scholarship 2026-27",
            "name": "National Post-Matric Merit Scholarship",
            "provider": "Ministry of Education, Govt. of India",
            "provider_type": "govt_central",
            "description": "Financial assistance for meritorious undergraduate and postgraduate students from low-income families to pursue higher education.",
            "amount_min": 50000,
            "amount_max": 50000,
            "amount_text": "₹50,000 per annum",
            "last_date": today + timedelta(days=18),
            "apply_url": "https://scholarships.gov.in",
            "steps": [
                "Register on the National Scholarship Portal using your Aadhaar and mobile number.",
                "Select 'National Post-Matric Merit Scholarship' under Central Schemes.",
                "Upload attested marksheet, income certificate, and bank passbook.",
                "Submit and inform your institution's nodal officer for verification.",
            ],
            "rules": [
                ("annual_family_income", "<=", 250000, True, False, "Annual family income must not exceed ₹2,50,000", "Total family income from all sources shall not exceed Rs. 2.50 Lakh per annum.", 1, 0.96),
                ("marks_percentage", ">=", 60, True, False, "Minimum 60% marks in previous qualifying exam", "Candidates must have secured at least 60% aggregate marks in the last qualifying examination.", 1, 0.95),
                ("education_level", "in", ["UG", "PG", "Diploma"], True, False, "Must be enrolled in UG, PG, or Diploma course", "Open to students pursuing Undergraduate, Postgraduate, or Diploma programmes.", 2, 0.92),
                ("age", "<=", 26, True, False, "Age must not exceed 26 years", "Applicant should not be older than 26 years as on closing date.", 2, 0.90),
            ],
            "docs": [
                ("Income Certificate", True, "Issued by Tehsildar / Revenue Officer", 3),
                ("Previous Year Marksheet", True, "Self-attested copy", 3),
                ("Aadhaar Card", True, "Linked with bank account", 3),
                ("Bonafide Student Certificate", True, "Signed by Principal / HOD", 3),
                ("Bank Passbook Front Page", True, "Showing account number & IFSC", 3),
            ],
        },
        {
            "title": "Karnataka Vidyasiri Higher Education Grant",
            "name": "Vidyasiri Food & Accommodation Scholarship",
            "provider": "Department of Backward Classes Welfare, Karnataka",
            "provider_type": "govt_state",
            "description": "Supports post-matric students from OBC, SC, and ST communities residing in Karnataka with tuition and hostel expenses.",
            "amount_min": 15000,
            "amount_max": 35000,
            "amount_text": "₹15,000 – ₹35,000 per annum",
            "last_date": today + timedelta(days=5),
            "apply_url": "https://ssp.postmatric.karnataka.gov.in",
            "steps": [
                "Create or update your student ID on the State Scholarship Portal (SSP).",
                "Complete e-KYC verification using Aadhaar.",
                "Enter RD numbers for caste and income certificates.",
                "Verify college details and submit application.",
            ],
            "rules": [
                ("state", "==", "Karnataka", True, False, "Must be a resident of Karnataka", "Applicants must possess valid Karnataka domicile.", 1, 0.95),
                ("category", "in", ["OBC", "SC", "ST"], True, False, "Applicable to OBC, SC, and ST categories", "Open to backward classes, SC, and ST students.", 1, 0.94),
                ("annual_family_income", "<=", 250000, True, False, "Annual family income up to ₹2,50,000", "Parental annual income must not exceed Rs. 2.5 Lakh.", 2, 0.93),
                ("hosteller", "==", True, False, True, "Preference for students staying in hostel/PG", "Preference is given to non-local students staying in rented accommodation or hostels.", 2, 0.85),
            ],
            "docs": [
                ("Caste & Income Certificate (RD Number)", True, "Valid digital certificate", 2),
                ("Domicile Certificate", True, "Proof of Karnataka residence", 2),
                ("Hostel / Rent Receipt", False, "Required if claiming accommodation grant", 2),
                ("Fee Receipt", True, "Current academic year receipt", 2),
            ],
        },
        {
            "title": "Pragati Technical Scholarship for Women",
            "name": "Pragati Scholarship for Girls in Engineering",
            "provider": "All India Council for Technical Education (AICTE)",
            "provider_type": "govt_central",
            "description": "Encourages female students to pursue technical degree and diploma education across AICTE-approved institutions.",
            "amount_min": 50000,
            "amount_max": 50000,
            "amount_text": "₹50,000 per annum",
            "last_date": today + timedelta(days=27),
            "apply_url": "https://www.aicte-india.org/schemes/students-development-schemes",
            "steps": [
                "Apply online via the AICTE Pragati / NSP portal.",
                "Upload admission letter from AICTE-approved institution.",
                "Attach family income certificate and Aadhaar details.",
                "Track institute verification status online.",
            ],
            "rules": [
                ("gender", "==", "Female", True, False, "Open exclusively to female students", "Only girl students are eligible to apply under Pragati scheme.", 1, 0.98),
                ("course", "in", ["B.Tech", "B.E", "Diploma", "Engineering"], True, False, "Must be enrolled in Engineering / Technical course", "Admitted to technical degree/diploma course in AICTE-approved college.", 1, 0.93),
                ("annual_family_income", "<=", 800000, True, False, "Annual family income must not exceed ₹8,00,000", "Family income from all sources should not exceed Rs. 8 Lakh per annum.", 2, 0.95),
            ],
            "docs": [
                ("Admission Letter", True, "AICTE approved institute confirmation", 2),
                ("Income Certificate", True, "Not more than ₹8 Lakh", 2),
                ("Class 10 & 12 Marksheets", True, "Scanned original copies", 2),
                ("Bank Account Details", True, "Student name must match Aadhaar", 2),
            ],
        },
        {
            "title": "Horizon Foundation STEM Excellence Fellowship",
            "name": "Horizon STEM Excellence Scholarship",
            "provider": "Horizon Philanthropic Foundation",
            "provider_type": "private",
            "description": "Merit-cum-means private scholarship supporting high-achieving undergraduate students in science, technology, and engineering.",
            "amount_min": 75000,
            "amount_max": 100000,
            "amount_text": "₹75,000 – ₹1,00,000 per annum",
            "last_date": today + timedelta(days=42),
            "apply_url": "https://example.org/horizon-stem",
            "steps": [
                "Fill out the online profile form on Horizon Foundation portal.",
                "Upload a 500-word Statement of Purpose (SOP).",
                "Provide academic transcripts and income proof.",
                "Shortlisted applicants attend a 20-minute online interview.",
            ],
            "rules": [
                ("marks_percentage", ">=", 75, True, False, "Minimum 75% marks in previous exam", "Minimum 75% aggregate score in the latest semester/board exam.", 1, 0.95),
                ("annual_family_income", "<=", 600000, True, False, "Annual family income must not exceed ₹6,00,000", "Annual household income must be below Rs. 6,00,000.", 1, 0.94),
                ("education_level", "==", "UG", True, False, "Enrolled in an Undergraduate program", "Applicable to full-time UG students only.", 1, 0.91),
                ("is_first_gen", "==", True, False, True, "Preference for first-generation college learners", "First-generation learners will receive bonus consideration during selection.", 2, 0.84),
            ],
            "docs": [
                ("Statement of Purpose (SOP)", True, "Max 500 words PDF", 3),
                ("Academic Transcripts", True, "All completed semesters", 3),
                ("Income Proof", True, "ITR or Income Certificate", 3),
                ("Recommendation Letter", False, "Optional faculty reference", 3),
            ],
        },
    ]

    for sample in samples:
        raw = f"[PAGE 1]\n{sample['name']}\nProvider: {sample['provider']}\n{sample['description']}\nAmount: {sample['amount_text']}\nLast Date: {sample['last_date']}"
        circular = Circular(
            title=sample["title"],
            source_type="text",
            raw_text=raw,
            page_count=1,
            extraction_method="seed",
            status="published",
        )
        db.add(circular)
        db.flush()

        sch = Scholarship(
            circular_id=circular.id,
            name=sample["name"],
            provider=sample["provider"],
            provider_type=sample["provider_type"],
            description=sample["description"],
            amount_min=sample["amount_min"],
            amount_max=sample["amount_max"],
            amount_text=sample["amount_text"],
            last_date=sample["last_date"],
            last_date_raw=sample["last_date"].strftime("%d %B %Y"),
            apply_url=sample["apply_url"],
            application_steps=sample["steps"],
            verification_status="published",
            extraction_confidence=0.94,
            is_active=True,
        )
        db.add(sch)
        db.flush()

        for field, op, val, mand, soft, desc, quote, pg, conf in sample["rules"]:
            db.add(
                EligibilityRule(
                    scholarship_id=sch.id,
                    group_id="default",
                    field=field,
                    operator=op,
                    value_json=val,
                    is_mandatory=mand,
                    is_soft_preference=soft,
                    description=desc,
                    raw_quote=quote,
                    source_page=pg,
                    confidence=conf,
                )
            )

        for doc_name, mand, notes, pg in sample["docs"]:
            db.add(
                RequiredDocument(
                    scholarship_id=sch.id,
                    doc_name=doc_name,
                    is_mandatory=mand,
                    notes=notes,
                    source_page=pg,
                )
            )

        created_counts["scholarships"] += 1

    db.commit()
    return created_counts
