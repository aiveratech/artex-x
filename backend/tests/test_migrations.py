from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect

from app.database import Base
from app import models  # noqa: F401


EXPECTED_TABLES = {
    "users",
    "user_sessions",
    "projects",
    "assets",
    "scope_authorizations",
    "audit_events",
    "assessment_tasks",
}


def migration_config() -> Config:
    return Config("alembic.ini")


def assert_application_schema(engine) -> None:
    inspector = inspect(engine)
    assert EXPECTED_TABLES <= set(inspector.get_table_names())

    assert {column["name"] for column in inspector.get_columns("assessment_tasks")} >= {
        "finished_at",
        "result_summary",
    }
    assert any(
        index["name"] == "ix_user_sessions_token_hash" and index["unique"]
        for index in inspector.get_indexes("user_sessions")
    )
    assert any(
        constraint["name"] == "uq_asset_project_identifier"
        for constraint in inspector.get_unique_constraints("assets")
    )


def test_alembic_upgrade_builds_complete_schema(tmp_path, monkeypatch) -> None:
    database_path = tmp_path / "migration-test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_path}")
    config = migration_config()

    command.upgrade(config, "head")

    engine = create_engine(f"sqlite:///{database_path}")
    try:
        assert_application_schema(engine)
    finally:
        engine.dispose()


def test_migrations_support_downgrade_and_reupgrade(tmp_path, monkeypatch) -> None:
    database_path = tmp_path / "migration-roundtrip.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_path}")
    config = migration_config()

    command.upgrade(config, "head")
    command.downgrade(config, "base")

    engine = create_engine(f"sqlite:///{database_path}")
    try:
        tables = set(inspect(engine).get_table_names())
        assert not (EXPECTED_TABLES & tables)
    finally:
        engine.dispose()

    command.upgrade(config, "head")

    engine = create_engine(f"sqlite:///{database_path}")
    try:
        assert_application_schema(engine)
    finally:
        engine.dispose()


def test_migrated_schema_matches_sqlalchemy_metadata(tmp_path, monkeypatch) -> None:
    database_path = tmp_path / "migration-drift.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_path}")
    command.upgrade(migration_config(), "head")

    engine = create_engine(f"sqlite:///{database_path}")
    try:
        with engine.connect() as connection:
            migration_context = MigrationContext.configure(
                connection,
                opts={"compare_type": True, "compare_server_default": True},
            )
            differences = compare_metadata(migration_context, Base.metadata)
        assert differences == []
    finally:
        engine.dispose()
