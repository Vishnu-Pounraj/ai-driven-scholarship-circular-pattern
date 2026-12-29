import re
from urllib.parse import unquote

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


def _build_engine():
    url = settings.DATABASE_URL
    connect_args = {}
    kwargs = {"pool_pre_ping": True}

    if url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    elif url.startswith("mysql"):
        kwargs["pool_recycle"] = 1800

    return create_engine(url, connect_args=connect_args, **kwargs)


def ensure_mysql_database_exists():
    """Create the target MySQL database if it does not exist yet.

    Supports both PyMySQL (`mysql+pymysql://`) and mysql.connector
    (`mysql+mysqlconnector://`).
    """
    raw_url = settings.DATABASE_URL
    if not raw_url.startswith("mysql"):
        return

    parsed = make_url(raw_url)
    db_name = (parsed.database or "").strip()
    if not db_name or not re.fullmatch(r"[A-Za-z0-9_]+", db_name):
        raise ValueError(f"Invalid MySQL database name in DATABASE_URL: {db_name!r}")

    host = parsed.host or "localhost"
    port = int(parsed.port or 3306)
    user = unquote(parsed.username or "root")
    password = unquote(parsed.password or "")

    create_sql = (
        f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )

    driver = parsed.drivername.lower()
    if "mysqlconnector" in driver:
        import mysql.connector

        conn = mysql.connector.connect(
            host=host, port=port, user=user, password=password
        )
        try:
            cursor = conn.cursor()
            cursor.execute(create_sql)
            cursor.close()
            conn.commit()
        finally:
            conn.close()
    else:
        import pymysql

        conn = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            charset="utf8mb4",
            autocommit=True,
        )
        try:
            with conn.cursor() as cursor:
                cursor.execute(create_sql)
        finally:
            conn.close()


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    # Ensure database exists in MySQL before creating tables
    ensure_mysql_database_exists()

    # Ensure all models are imported before creating tables
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
