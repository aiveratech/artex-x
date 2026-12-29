import ipaddress
import re
from datetime import UTC, datetime, timedelta
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Cookie, Depends, FastAPI, HTTPException, Response, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AssessmentTask, Asset, AuditEvent, Project, ScopeAuthorization, User
from app.schemas import (
    AssessmentTaskCreate,
    AssessmentTaskRead,
    AssetCreate,
    AssetRead,
    AuditEventRead,
    AuthorizationCreate,
    AuthorizationRead,
    ProjectCreate,
    ProjectRead,
    UserCreate,
    UserLogin,
    UserRead,
)
from app.security import (
    SESSION_COOKIE_NAME,
    SESSION_TTL,
    cookie_secure,
    create_session,
    get_user_for_token,
    hash_password,
    revoke_session,
    verify_password,
)

app = FastAPI(
    title="ARTEX-X API",
    version="0.1.0",
    description="Local-first, authorization-gated cybersecurity assessment API.",
)
Db = Annotated[Session, Depends(get_db)]
SessionCookie = Annotated[str | None, Cookie(alias=SESSION_COOKIE_NAME)]


def audit(
    db: Session,
    event_type: str,
    resource_type: str,
    resource_id: str | None,
    actor_id: str | None,
    project_id: str | None = None,
    details: dict | None = None,
) -> None:
    db.add(
        AuditEvent(
            actor_id=actor_id,
            project_id=project_id,
            event_type=event_type,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
        )
    )


def require_user(db: Session, token: str | None) -> User:
    return get_user_for_token(db, token)


def owned_project(db: Session, project_id: str, user: User) -> Project:
    project = db.scalar(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def normalize_host(value: str) -> str:
    candidate = value.strip().lower()
    if candidate.startswith(("https://", "http://")):
        parsed = urlsplit(candidate)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Scope URLs must use HTTPS and contain a valid host")
        candidate = parsed.hostname
    candidate = candidate.rstrip(".")
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        pass
    if len(candidate) > 253 or not re.fullmatch(
        r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}",
        candidate,
    ):
        raise ValueError("Scope entries must be valid domain names, IP addresses, or HTTPS URLs")
    return candidate


def normalize_asset(kind: str, identifier: str) -> tuple[str, str]:
    raw = identifier.strip()
    if kind == "ip":
        try:
            return kind, str(ipaddress.ip_address(raw))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Asset must be a valid IP address") from exc
    if kind == "domain":
        try:
            host = normalize_host(raw)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if host != raw.lower().rstrip(".") or "://" in raw:
            raise HTTPException(status_code=422, detail="Domain assets must contain only a hostname")
        return kind, host
    try:
        parsed = urlsplit(raw)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError
        host = normalize_host(parsed.hostname)
        if parsed.port and not 1 <= parsed.port <= 65535:
            raise ValueError
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail="URL assets must be valid HTTPS URLs") from exc
    return kind, raw


def normalize_scope_entry(value: str) -> str:
    candidate = value.strip().lower()
    if candidate.startswith("*."):
        base = normalize_host(candidate[2:])
        try:
            ipaddress.ip_address(base)
        except ValueError:
            return "*." + base
        raise ValueError("Wildcard scope entries cannot be IP addresses")
    return normalize_host(candidate)


def scope_allows(scope: list[str], host: str) -> bool:
    try:
        target_ip = ipaddress.ip_address(host)
    except ValueError:
        target_ip = None
    for entry in scope:
        try:
            if entry.startswith("*."):
                authorized = normalize_host(entry[2:])
                if target_ip is None and host.endswith("." + authorized) and host != authorized:
                    return True
                continue
            authorized = normalize_host(entry)
        except ValueError:
            continue
        if target_ip is not None:
            try:
                if target_ip == ipaddress.ip_address(authorized):
                    return True
            except ValueError:
                continue
        elif host == authorized:
            return True
    return False


def active_authorizations(db: Session, project_id: str) -> list[ScopeAuthorization]:
    records = db.scalars(
        select(ScopeAuthorization).where(
            ScopeAuthorization.project_id == project_id,
            ScopeAuthorization.revoked_at.is_(None),
        )
    ).all()
    now = datetime.now(UTC)
    active = []
    for record in records:
        expires = record.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=UTC)
        if expires > now:
            active.append(record)
    return active


@app.get("/api/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "artex-x-api", "version": "0.1.0"}


@app.get("/api/health/database", tags=["system"])
def database_health(db: Db) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ok", "database": "connected"}


@app.post("/api/auth/register", response_model=UserRead, status_code=status.HTTP_201_CREATED, tags=["auth"])
def register(payload: UserCreate, response: Response, db: Db) -> User:
    user = User(email=payload.email, password_hash=hash_password(payload.password))
    db.add(user)
    try:
        db.flush()
        audit(db, "auth.register", "user", user.id, user.id)
        token = create_session(db, user)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email is already registered") from exc
    response.set_cookie(
        SESSION_COOKIE_NAME,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        secure=cookie_secure(),
        samesite="lax",
        path="/",
    )
    return user


@app.post("/api/auth/login", response_model=UserRead, tags=["auth"])
def login(payload: UserLogin, response: Response, db: Db) -> User:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_session(db, user)
    audit(db, "auth.login", "user", user.id, user.id)
    db.commit()
    response.set_cookie(
        SESSION_COOKIE_NAME,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        secure=cookie_secure(),
        samesite="lax",
        path="/",
    )
    return user


@app.post("/api/auth/logout", status_code=status.HTTP_204_NO_CONTENT, tags=["auth"])
def logout(response: Response, db: Db, token: SessionCookie = None) -> Response:
    revoke_session(db, token)
    response.delete_cookie(SESSION_COOKIE_NAME, path="/", httponly=True, secure=cookie_secure(), samesite="lax")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@app.get("/api/auth/me", response_model=UserRead, tags=["auth"])
def me(db: Db, token: SessionCookie = None) -> User:
    return require_user(db, token)


@app.get("/api/projects", response_model=list[ProjectRead], tags=["projects"])
def list_projects(db: Db, token: SessionCookie = None) -> list[Project]:
    user = require_user(db, token)
    return list(db.scalars(select(Project).where(Project.owner_id == user.id).order_by(Project.created_at.desc())))


@app.post("/api/projects", response_model=ProjectRead, status_code=status.HTTP_201_CREATED, tags=["projects"])
def create_project(payload: ProjectCreate, db: Db, token: SessionCookie = None) -> Project:
    user = require_user(db, token)
    project = Project(owner_id=user.id, name=payload.name.strip(), description=payload.description)
    db.add(project)
    db.flush()
    audit(db, "project.create", "project", project.id, user.id, project.id)
    db.commit()
    db.refresh(project)
    return project


@app.get("/api/projects/{project_id}", response_model=ProjectRead, tags=["projects"])
def get_project(project_id: str, db: Db, token: SessionCookie = None) -> Project:
    return owned_project(db, project_id, require_user(db, token))


@app.post(
    "/api/projects/{project_id}/authorizations",
    response_model=AuthorizationRead,
    status_code=status.HTTP_201_CREATED,
    tags=["scope"],
)
def create_authorization(
    project_id: str, payload: AuthorizationCreate, db: Db, token: SessionCookie = None
) -> ScopeAuthorization:
    user = require_user(db, token)
    project = owned_project(db, project_id, user)
    if not payload.confirm_authorized:
        raise HTTPException(status_code=400, detail="Explicit authorization confirmation is required")
    now = datetime.now(UTC)
    expires = payload.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=UTC)
    if expires <= now or expires > now + timedelta(days=365):
        raise HTTPException(status_code=422, detail="Authorization expiry must be within the next 365 days")
    try:
        scope = list(dict.fromkeys(normalize_scope_entry(item) for item in payload.scope))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    authorization = ScopeAuthorization(
        project_id=project.id,
        approved_by=user.id,
        scope=scope,
        approval_reference=payload.approval_reference.strip(),
        expires_at=expires,
    )
    db.add(authorization)
    db.flush()
    audit(
        db,
        "scope.authorization.created",
        "scope_authorization",
        authorization.id,
        user.id,
        project.id,
        {"scope": scope, "approval_reference": authorization.approval_reference},
    )
    db.commit()
    db.refresh(authorization)
    return authorization


@app.get(
    "/api/projects/{project_id}/authorizations",
    response_model=list[AuthorizationRead],
    tags=["scope"],
)
def list_authorizations(project_id: str, db: Db, token: SessionCookie = None) -> list[ScopeAuthorization]:
    user = require_user(db, token)
    owned_project(db, project_id, user)
    return list(
        db.scalars(
            select(ScopeAuthorization)
            .where(ScopeAuthorization.project_id == project_id)
            .order_by(ScopeAuthorization.approved_at.desc())
        )
    )


@app.post(
    "/api/projects/{project_id}/assets",
    response_model=AssetRead,
    status_code=status.HTTP_201_CREATED,
    tags=["assets"],
)
def create_asset(project_id: str, payload: AssetCreate, db: Db, token: SessionCookie = None) -> Asset:
    user = require_user(db, token)
    project = owned_project(db, project_id, user)
    authorizations = active_authorizations(db, project.id)
    if not authorizations:
        raise HTTPException(status_code=403, detail="A current authorization record is required")
    kind, identifier = normalize_asset(payload.kind, payload.identifier)
    host = identifier
    if kind == "url":
        host = urlsplit(identifier).hostname or ""
    if not any(scope_allows(item.scope, host) for item in authorizations):
        raise HTTPException(status_code=403, detail="Asset is outside the approved scope")
    asset = Asset(project_id=project.id, kind=kind, identifier=identifier)
    db.add(asset)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Asset already exists in this project") from exc
    audit(db, "asset.create", "asset", asset.id, user.id, project.id, {"kind": kind, "identifier": identifier})
    db.commit()
    db.refresh(asset)
    return asset


@app.get("/api/projects/{project_id}/assets", response_model=list[AssetRead], tags=["assets"])
def list_assets(project_id: str, db: Db, token: SessionCookie = None) -> list[Asset]:
    user = require_user(db, token)
    owned_project(db, project_id, user)
    return list(
        db.scalars(select(Asset).where(Asset.project_id == project_id).order_by(Asset.created_at.desc()))
    )


@app.post(
    "/api/projects/{project_id}/authorizations/{authorization_id}/revoke",
    response_model=AuthorizationRead,
    tags=["scope"],
)
def revoke_authorization(
    project_id: str,
    authorization_id: str,
    db: Db,
    token: SessionCookie = None,
) -> ScopeAuthorization:
    user = require_user(db, token)
    owned_project(db, project_id, user)
    authorization = db.scalar(
        select(ScopeAuthorization).where(
            ScopeAuthorization.id == authorization_id,
            ScopeAuthorization.project_id == project_id,
        )
    )
    if authorization is None:
        raise HTTPException(status_code=404, detail="Authorization record not found")
    if authorization.revoked_at is None:
        authorization.revoked_at = datetime.now(UTC)
        audit(
            db,
            "scope.authorization.revoked",
            "scope_authorization",
            authorization.id,
            user.id,
            project_id,
        )
        db.commit()
        db.refresh(authorization)
    return authorization


@app.get(
    "/api/projects/{project_id}/audit-events",
    response_model=list[AuditEventRead],
    tags=["audit"],
)
def list_audit_events(project_id: str, db: Db, token: SessionCookie = None) -> list[AuditEvent]:
    user = require_user(db, token)
    owned_project(db, project_id, user)
    return list(
        db.scalars(
            select(AuditEvent)
            .where(AuditEvent.project_id == project_id)
            .order_by(AuditEvent.created_at.desc())
            .limit(200)
        )
    )


@app.post(
    "/api/projects/{project_id}/tasks",
    response_model=AssessmentTaskRead,
    status_code=status.HTTP_201_CREATED,
    tags=["tasks"],
)
def create_assessment_task(
    project_id: str,
    payload: AssessmentTaskCreate,
    db: Db,
    token: SessionCookie = None,
) -> AssessmentTask:
    user = require_user(db, token)
    project = owned_project(db, project_id, user)
    asset = db.scalar(
        select(Asset).where(Asset.id == payload.asset_id, Asset.project_id == project.id)
    )
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found in this project")
    authorizations = active_authorizations(db, project.id)
    host = asset.identifier
    if asset.kind == "url":
        host = urlsplit(asset.identifier).hostname or ""
    if not authorizations or not any(scope_allows(item.scope, host) for item in authorizations):
        raise HTTPException(status_code=403, detail="A current authorization covering this asset is required")
    task = AssessmentTask(
        project_id=project.id,
        asset_id=asset.id,
        requested_by=user.id,
        task_type=payload.task_type,
        status="queued",
    )
    db.add(task)
    db.flush()
    audit(
        db,
        "assessment_task.queued",
        "assessment_task",
        task.id,
        user.id,
        project.id,
        {"asset_id": asset.id, "task_type": task.task_type},
    )
    db.commit()
    db.refresh(task)
    return task


@app.get(
    "/api/projects/{project_id}/tasks",
    response_model=list[AssessmentTaskRead],
    tags=["tasks"],
)
def list_assessment_tasks(
    project_id: str,
    db: Db,
    token: SessionCookie = None,
) -> list[AssessmentTask]:
    user = require_user(db, token)
    owned_project(db, project_id, user)
    return list(
        db.scalars(
            select(AssessmentTask)
            .where(AssessmentTask.project_id == project_id)
            .order_by(AssessmentTask.created_at.desc())
        )
    )


@app.post(
    "/api/projects/{project_id}/tasks/{task_id}/cancel",
    response_model=AssessmentTaskRead,
    tags=["tasks"],
)
def cancel_assessment_task(
    project_id: str,
    task_id: str,
    db: Db,
    token: SessionCookie = None,
) -> AssessmentTask:
    user = require_user(db, token)
    owned_project(db, project_id, user)
    task = db.scalar(
        select(AssessmentTask).where(
            AssessmentTask.id == task_id,
            AssessmentTask.project_id == project_id,
        )
    )
    if task is None:
        raise HTTPException(status_code=404, detail="Assessment task not found")
    if task.status != "queued":
        raise HTTPException(status_code=409, detail="Only queued tasks can be cancelled")
    task.status = "cancelled"
    task.cancelled_at = datetime.now(UTC)
    task.finished_at = task.cancelled_at
    task.result_summary = "Cancelled before worker processing; no target interaction was performed."
    audit(db, "assessment_task.cancelled", "assessment_task", task.id, user.id, project_id)
    db.commit()
    db.refresh(task)
    return task
