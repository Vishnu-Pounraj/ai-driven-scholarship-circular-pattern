"""Standalone MySQL setup script supporting PyMySQL and mysql.connector.

Usage:
    python setup_mysql.py
"""

from app.config import settings
from app.database import SessionLocal, init_db
from app.services.seed import seed_initial_data


def main():
    driver = settings.DATABASE_URL.split("://", 1)[0]
    print(f"Connecting with driver: {driver}")
    init_db()
    db = SessionLocal()
    try:
        counts = seed_initial_data(db)
        print(f"MySQL database and tables are ready. Seed summary: {counts}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
