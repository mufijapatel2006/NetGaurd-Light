import logging
from typing import Generator, Tuple
from sqlalchemy import create_engine, text, Engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import OperationalError

from app.core.config import settings

logger = logging.getLogger("netguard.database")


def create_db_engine() -> Tuple[Engine, str]:
    """
    Create an SQLAlchemy engine.
    Attempts primary PostgreSQL connection first; if unreachable and fallback is
    enabled, switches seamlessly to local SQLite.
    """
    primary_url = settings.get_database_url()

    try:
        if primary_url.startswith("sqlite"):
            db_engine = create_engine(
                primary_url,
                connect_args={"check_same_thread": False},
                echo=settings.DB_ECHO,
            )
        else:
            db_engine = create_engine(
                primary_url,
                connect_args={"connect_timeout": 2},
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                pool_timeout=settings.DB_POOL_TIMEOUT,
                echo=settings.DB_ECHO,
                pool_pre_ping=True,
            )

        with db_engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        logger.info(
            "Connected to primary database: %s",
            primary_url.split("@")[-1] if "@" in primary_url else primary_url,
        )
        return db_engine, primary_url
    except (OperationalError, Exception) as exc:
        if settings.USE_SQLITE_FALLBACK:
            sqlite_url = f"sqlite:///{settings.SQLITE_DB_PATH}"
            logger.warning(
                "PostgreSQL unavailable (%s). Falling back to SQLite at %s",
                exc,
                settings.SQLITE_DB_PATH,
            )
            fallback_engine = create_engine(
                sqlite_url,
                connect_args={"check_same_thread": False},
                echo=settings.DB_ECHO,
            )
            return fallback_engine, sqlite_url
        logger.error("Database connection failed: %s", exc)
        raise


engine, ACTIVE_DATABASE_URL = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session and closing it afterward."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
