from datetime import datetime

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Asset, AuditEvent, Project, ScopeAuthorization, User


def test_initial_schema_creates_all_platform_tables() -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    tables = set(inspect(engine).get_table_names())
    assert {"users", "projects", "assets", "scope_authorizations", "audit_events", "user_sessions"} <= tables


def test_project_asset_and_authorization_relationships() -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()

    user = User(email="owner@example.test", password_hash="test-hash")
    session.add(user)
    session.flush()
    project = Project(owner=user, name="Authorized lab")
    session.add(project)
    session.flush()
    asset = Asset(project=project, kind="domain", identifier="example.test")
    authorization = ScopeAuthorization(
        project=project,
        approved_by=user.id,
        scope=["example.test"],
        approval_reference="AUTH-TEST-001",
        expires_at=datetime(2030, 1, 1),
    )
    session.add_all([asset, authorization])
    session.commit()

    assert session.query(Project).filter_by(name="Authorized lab").one().owner.email == user.email
    assert session.query(Asset).filter_by(identifier="example.test").one().project_id == project.id
    assert session.query(ScopeAuthorization).filter_by(approval_reference="AUTH-TEST-001").one()
    assert AuditEvent.__tablename__ == "audit_events"
    session.close()
