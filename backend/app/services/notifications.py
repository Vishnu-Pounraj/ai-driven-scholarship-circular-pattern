from datetime import date

from sqlalchemy.orm import Session

from app.models import Notification, Scholarship, StudentApplication, User
from app.services.eligibility import evaluate_scholarship


def generate_deadline_notifications(db: Session, user: User) -> int:
    """Create in-app deadline reminders for saved/eligible scholarships closing within 30 days."""
    today = date.today()
    created = 0

    tracked_ids = {
        app.scholarship_id
        for app in db.query(StudentApplication)
        .filter(StudentApplication.user_id == user.id, StudentApplication.reminder_enabled.is_(True))
        .all()
    }

    scholarships = (
        db.query(Scholarship)
        .filter(Scholarship.is_active.is_(True), Scholarship.last_date.is_not(None))
        .all()
    )

    existing_keys = {
        (n.scholarship_id, n.title)
        for n in db.query(Notification)
        .filter(Notification.user_id == user.id, Notification.type == "deadline_reminder")
        .all()
    }

    for sch in scholarships:
        days_left = (sch.last_date - today).days
        if days_left < 0 or days_left > 30:
            continue

        is_tracked = sch.id in tracked_ids
        if not is_tracked:
            ev = evaluate_scholarship(sch, user.profile)
            if ev.status == "not_eligible":
                continue

        if days_left == 0:
            bucket = "Closes Today"
        elif days_left <= 3:
            bucket = f"Closing in {days_left} day(s)"
        elif days_left <= 7:
            bucket = "Closing this week"
        else:
            bucket = "Closing soon"

        title = f"{bucket}: {sch.name}"[:250]
        if (sch.id, title) in existing_keys:
            continue

        msg = (
            f"The deadline for {sch.name} ({sch.provider}) is {sch.last_date.strftime('%d %b %Y')}. "
            f"Review your document checklist and submit before closing."
        )
        db.add(
            Notification(
                user_id=user.id,
                scholarship_id=sch.id,
                type="deadline_reminder",
                title=title,
                message=msg,
            )
        )
        existing_keys.add((sch.id, title))
        created += 1

    if created:
        db.commit()
    return created
