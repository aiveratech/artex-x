from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base, get_db
from app.main import app

client = TestClient(app)


def test_health_returns_ok() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "artex-x-api",
        "version": "0.1.0",
    }


def test_database_health_uses_injected_database() -> None:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine)()

    def override_get_db() -> Generator[Session, None, None]:
        yield test_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        response = client.get("/api/health/database")
    finally:
        app.dependency_overrides.clear()
        test_session.close()
        engine.dispose()

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
