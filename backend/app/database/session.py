"""SQLite database configuration, FK enforcement, and safe schema migrations."""

from collections.abc import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine_kwargs: dict = {"echo": False}
if settings.DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(settings.DATABASE_URL, **engine_kwargs)

if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
        """Ensure SQLite enforces foreign key constraints and ON DELETE CASCADE."""
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=Session,
)


class Base(DeclarativeBase):
    """Base declarative class for ORM models."""


# Additive, non-destructive column migrations keyed by (table_name, column_name).
SAFE_COLUMN_MIGRATIONS: tuple[tuple[str, str, str, str | None], ...] = (
    (
        "conversations",
        "user_id",
        "ALTER TABLE conversations ADD COLUMN user_id VARCHAR(64)",
        "CREATE INDEX IF NOT EXISTS ix_conversations_user_id ON conversations (user_id)",
    ),
    (
        "learning_feedback",
        "topic",
        "ALTER TABLE learning_feedback ADD COLUMN topic VARCHAR(120)",
        None,
    ),
    (
        "learning_activities",
        "adaptive_reason",
        "ALTER TABLE learning_activities ADD COLUMN adaptive_reason TEXT",
        None,
    ),
)


def apply_safe_migrations(target_engine=None) -> list[str]:
    """Safely apply additive column migrations without deleting or overwriting user data."""
    active_engine = target_engine or engine
    inspector = inspect(active_engine)
    existing_tables = set(inspector.get_table_names())
    applied: list[str] = []

    for table_name, column_name, alter_sql, index_sql in SAFE_COLUMN_MIGRATIONS:
        if table_name not in existing_tables:
            continue
        existing_columns = {col["name"] for col in inspector.get_columns(table_name)}
        if column_name not in existing_columns:
            with active_engine.begin() as conn:
                conn.execute(text(alter_sql))
                if index_sql:
                    conn.execute(text(index_sql))
            applied.append(f"{table_name}.{column_name}")
    return applied


def init_db() -> None:
    """Create database tables and apply non-destructive column migrations."""
    import app.models  # noqa: F401 - ensures ORM models are registered on Base.metadata

    Base.metadata.create_all(bind=engine)
    apply_safe_migrations(engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def verify_database_connection() -> bool:
    """Execute a lightweight query to confirm database connectivity."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return True
