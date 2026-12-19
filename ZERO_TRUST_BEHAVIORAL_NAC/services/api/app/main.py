from datetime import datetime, timedelta, timezone
from hashlib import sha256
import secrets
from uuid import UUID, uuid4
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DbSession, sessionmaker
from .domain import PolicyInput, RiskBand, SessionState, decide_policy, state_after_risk
from .models import (
    AuditEvent,
    AuthorizationDecision,
    Base,
    BehaviorWindow,
    ConsentRecord,
    EnrollmentRun,
    EnforcementAction,
    ExportJob,
    ModelVersion,
    OidcAttempt,
    RegisteredDevice,
    ResearchDataRetentionAction,
    RiskAssessment,
    Session,
    User,
)
from .oidc import authorization_url, create_attempt, redeem_code, validate_id_token
from .exports import load_export, write_research_manifest
from .rate_limit import RateLimitUnavailable, RedisSlidingWindowRateLimiter
from .ml import (
    anomaly_score,
    assert_session_disjoint,
    load_trusted_model,
    save_trusted_model,
    score_distribution,
    session_grouped_split,
    train_pipeline,
)
from .schemas import (
    AuthzCheck,
    BehaviorWindowIn,
    ConsentIn,
    DeviceRegistrationIn,
    EnrollmentStartIn,
    ExportRequestIn,
    ModelEvaluateIn,
    ModelPromoteIn,
    ModelTrainIn,
    PolicyEvaluateIn,
    RevokeIn,
)
from .settings import settings

cfg = settings()
engine = create_engine(cfg.database_url, future=True)
Db = sessionmaker(engine, expire_on_commit=False)
app = FastAPI(title="Zero-Trust Behavioral NAC API", version="1.0.0")
behavior_window_limiter = RedisSlidingWindowRateLimiter(
    cfg.redis_url,
    cfg.behavior_window_rate_limit,
    cfg.behavior_window_rate_window_seconds,
)


def db_session():
    with Db() as db:
        yield db


def correlation_id(request: Request) -> str:
    return request.headers.get("x-correlation-id", "uncorrelated")[:64]


def require_internal(x_internal_authz: str = Header(default="")):
    if x_internal_authz != cfg.internal_authz_token:
        raise HTTPException(status_code=401, detail="internal authentication required")


def require_actor(request: Request, db: DbSession = Depends(db_session)) -> Session:
    """Browser-facing handlers use only the HttpOnly opaque session cookie."""
    x_session_id = request.cookies.get("zt_session", "")
    try:
        sid = str(UUID(x_session_id))
    except ValueError:
        raise HTTPException(status_code=401, detail="valid session required")
    current = db.get(Session, sid)
    if (
        not current
        or current.revoked_at
        or current.expires_at <= datetime.now(timezone.utc)
    ):
        raise HTTPException(status_code=401, detail="active session required")
    return current


def require_csrf(request: Request) -> None:
    """Double-submit guard for cookie-authenticated state changes."""
    token = request.headers.get("x-csrf-token", "")
    cookie = request.cookies.get("zt_csrf", "")
    if not token or not cookie or not secrets.compare_digest(token, cookie):
        raise HTTPException(status_code=403, detail="CSRF validation failed")


def enforce_behavior_window_rate_limit(
    actor: Session = Depends(require_actor),
) -> None:
    """Limit accepted and rejected telemetry attempts per opaque app session."""
    try:
        result = behavior_window_limiter.check(actor.id)
    except RateLimitUnavailable:
        # Do not silently accept an unbounded telemetry flood if the shared
        # limiter is unavailable. A client may retry after the dependency recovers.
        raise HTTPException(503, "behavior intake rate limiter unavailable")
    if not result.allowed:
        raise HTTPException(
            429,
            "behavior submission rate limit exceeded",
            headers={"Retry-After": str(result.retry_after_seconds)},
        )


def is_admin(s: Session, db: DbSession) -> bool:
    u = db.get(User, s.user_id)
    return bool(u and u.role == "admin")


def pseudonym_for(subject: str) -> str:
    return "P-" + sha256(f"{cfg.session_signing_secret}:{subject}".encode()).hexdigest()[:16]


def auth_strength(claims: dict) -> int:
    raw_amr = claims.get("amr", [])
    amr = {item.lower() for item in raw_amr if isinstance(raw_amr, list) and isinstance(item, str)}
    return 2 if "otp" in amr or "mfa" in amr else 1


def role_from_claims(claims: dict) -> str:
    """Map only validated realm roles; browsers never supply this value."""
    realm_access = claims.get("realm_access", {})
    raw_roles = realm_access.get("roles", []) if isinstance(realm_access, dict) else []
    roles = {role for role in raw_roles if isinstance(raw_roles, list) and isinstance(role, str)}
    if "admin" in roles:
        return "admin"
    if "researcher" in roles:
        return "researcher"
    return "participant"


def set_session_cookies(response: RedirectResponse, session_id: str) -> None:
    response.set_cookie("zt_session", session_id, max_age=cfg.session_hours * 3600, httponly=True, secure=cfg.cookie_secure, samesite="lax", path="/")
    response.set_cookie("zt_csrf", UUID(session_id).hex, max_age=cfg.session_hours * 3600, httponly=False, secure=cfg.cookie_secure, samesite="lax", path="/")


@app.on_event("startup")
def create_tables_for_local_demo():
    # Alembic migration is supplied for production; sqlite demo needs tables at startup.
    if cfg.database_url.startswith("sqlite"):
        Base.metadata.create_all(engine)


@app.get("/api/v1/health/live")
def live():
    return {"status": "live"}


@app.get("/api/v1/health/ready")
def ready(db: DbSession = Depends(db_session)):
    db.execute(select(User).limit(1))
    return {"status": "ready"}


@app.get("/api/v1/auth/login")
def login(return_path: str = "/", db: DbSession = Depends(db_session)):
    attempt = create_attempt(db, cfg, return_path)
    return RedirectResponse(authorization_url(attempt, cfg), status_code=302)


@app.get("/api/v1/auth/step-up")
def step_up(request: Request, actor: Session = Depends(require_actor), db: DbSession = Depends(db_session)):
    attempt = create_attempt(db, cfg, "/", step_up_for=actor.id)
    return RedirectResponse(authorization_url(attempt, cfg, step_up=True), status_code=302)


@app.get("/api/v1/auth/callback")
async def callback(code: str, state: str, db: DbSession = Depends(db_session)):
    attempt = db.scalar(select(OidcAttempt).where(OidcAttempt.state == state))
    if not attempt or attempt.consumed_at or attempt.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(401, "invalid or expired OIDC state")
    attempt.consumed_at = datetime.now(timezone.utc)
    db.commit()
    tokens = await redeem_code(code, attempt, cfg)
    claims = await validate_id_token(tokens["id_token"], attempt.nonce, cfg)
    subject = str(claims["sub"])
    strength = auth_strength(claims)
    if attempt.step_up_for_session_id:
        existing = db.get(Session, attempt.step_up_for_session_id)
        if not existing or existing.idp_subject != subject or existing.revoked_at:
            raise HTTPException(401, "step-up subject/session mismatch")
        existing.auth_strength = max(existing.auth_strength, strength)
        existing.state_version += 1
        db.add(AuditEvent(correlation_id="oidc", actor_user_id=existing.user_id, event_type="step_up_completed", payload={"auth_strength": existing.auth_strength, "amr": claims.get("amr", [])}))
        db.commit()
        response = RedirectResponse(attempt.return_path, status_code=303)
        set_session_cookies(response, existing.id)
        return response
    user = db.scalar(select(User).where(User.idp_subject == subject))
    role = role_from_claims(claims)
    if not user:
        user = User(idp_subject=subject, pseudonym=pseudonym_for(subject), role=role)
        db.add(user)
        db.flush()
    elif user.role != role:
        previous_role = user.role
        user.role = role
        db.add(
            AuditEvent(
                correlation_id="oidc",
                actor_user_id=user.id,
                event_type="identity_role_synchronized",
                payload={"previous_role": previous_role, "new_role": role},
            )
        )
    consent = db.scalar(select(ConsentRecord).where(ConsentRecord.user_id == user.id, ConsentRecord.active.is_(True)))
    state_value = SessionState.ENROLLED_ALLOWED if user.enrollment_state == "active" and consent else SessionState.AUTHENTICATED_UNENROLLED
    session = Session(user_id=user.id, idp_subject=subject, state=state_value, auth_strength=strength, expires_at=datetime.now(timezone.utc) + timedelta(hours=cfg.session_hours))
    db.add(session)
    # Retain only non-secret authentication context for verification/audit. Never
    # store the authorization code, ID token, access token, or refresh token.
    db.add(AuditEvent(
        correlation_id="oidc",
        actor_user_id=user.id,
        event_type="oidc_login",
        payload={
            "auth_strength": strength,
            "roles": claims.get("realm_access", {}).get("roles", []),
            "amr": claims.get("amr", []),
            "acr": claims.get("acr"),
        },
    ))
    db.commit()
    response = RedirectResponse(attempt.return_path, status_code=303)
    set_session_cookies(response, session.id)
    return response


@app.get("/api/v1/auth/session")
def session_status(actor: Session = Depends(require_actor), db: DbSession = Depends(db_session)):
    user = db.get(User, actor.user_id)
    consent = db.scalar(select(ConsentRecord).where(ConsentRecord.user_id == user.id, ConsentRecord.active.is_(True)))
    return {"id": actor.id, "state": actor.state, "auth_strength": actor.auth_strength, "role": user.role, "consent_active": bool(consent), "expires_at": actor.expires_at}


@app.post("/api/v1/consent", status_code=201)
def record_consent(
    body: ConsentIn,
    request: Request,
    actor: Session = Depends(require_actor),
    _: None = Depends(require_csrf),
    db: DbSession = Depends(db_session),
):
    record = ConsentRecord(user_id=actor.user_id, scopes=sorted(set(body.scopes)), active=True, export_eligible=body.export_eligible)
    db.add(record)
    db.add(AuditEvent(correlation_id=correlation_id(request), actor_user_id=actor.user_id, event_type="consent_recorded", payload={"scopes": record.scopes, "export_eligible": body.export_eligible}))
    db.commit()
    return {"id": record.id, "active": record.active, "scopes": record.scopes}


@app.post("/api/v1/consent/withdraw")
def withdraw_consent(
    request: Request,
    actor: Session = Depends(require_actor),
    _: None = Depends(require_csrf),
    db: DbSession = Depends(db_session),
):
    timestamp = datetime.now(timezone.utc)
    records = db.scalars(select(ConsentRecord).where(ConsentRecord.user_id == actor.user_id, ConsentRecord.active.is_(True))).all()
    for record in records:
        record.active, record.withdrawn_at = False, timestamp
    if actor.state == SessionState.ENROLLED_ALLOWED:
        actor.state, actor.state_version = SessionState.AUTHENTICATED_UNENROLLED, actor.state_version + 1
    db.add(ResearchDataRetentionAction(user_id=actor.user_id, action="withdrawal_requested", rationale="participant withdrew behavioral research consent", executed_by=actor.user_id))
    db.add(AuditEvent(correlation_id=correlation_id(request), actor_user_id=actor.user_id, event_type="consent_withdrawn", payload={"records": len(records)}))
    db.commit()
    return {"withdrawn": len(records), "session_state": actor.state}


@app.post("/api/v1/devices", status_code=201)
def register_device(
    body: DeviceRegistrationIn,
    request: Request,
    actor: Session = Depends(require_actor),
    _: None = Depends(require_csrf),
    db: DbSession = Depends(db_session),
):
    device = RegisteredDevice(user_id=actor.user_id, enrollment_label=body.enrollment_label, observed_context=body.context)
    db.add(device)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "device enrollment label already exists")
    db.add(AuditEvent(correlation_id=correlation_id(request), actor_user_id=actor.user_id, event_type="device_registered", payload={"device_id": device.id}))
    db.commit()
    return {"id": device.id, "label": device.enrollment_label, "trust_claim_limitations": device.trust_claim_limitations}


@app.post("/api/v1/enrollments", status_code=201)
def start_enrollment(
    body: EnrollmentStartIn,
    request: Request,
    actor: Session = Depends(require_actor),
    _: None = Depends(require_csrf),
    db: DbSession = Depends(db_session),
):
    consent = db.scalar(select(ConsentRecord).where(ConsentRecord.user_id == actor.user_id, ConsentRecord.active.is_(True)))
    if not consent:
        raise HTTPException(403, "active behavioral research consent required")
    run = EnrollmentRun(
        user_id=actor.user_id,
        device_context=body.device_context,
        non_research_test=cfg.local_demo_mode,
    )
    db.add(run)
    db.add(AuditEvent(correlation_id=correlation_id(request), actor_user_id=actor.user_id, event_type="enrollment_started", payload={"enrollment_id": run.id}))
    db.commit()
    return {
        "id": run.id,
        "status": run.status,
        "usable_windows": run.usable_windows,
        "training_eligible": not run.non_research_test,
    }


@app.get("/api/v1/participants")
def list_participants(
    offset: int = 0,
    limit: int = 25,
    actor: Session = Depends(require_actor),
    db: DbSession = Depends(db_session),
):
    require_admin(actor, db)
    if offset < 0 or not 1 <= limit <= 100:
        raise HTTPException(422, "invalid pagination")
    users = db.scalars(select(User).order_by(User.created_at.desc()).offset(offset).limit(limit)).all()
    return {"items": [{"id": u.id, "pseudonym": u.pseudonym, "role": u.role, "enrollment_state": u.enrollment_state} for u in users], "offset": offset, "limit": limit}


def require_admin(actor: Session, db: DbSession) -> User:
    user = db.get(User, actor.user_id)
    if not user or user.role != "admin":
        raise HTTPException(403, "admin role required")
    if actor.auth_strength < 2:
        raise HTTPException(403, "administrator MFA required")
    return user


@app.get("/api/v1/admin/overview")
def admin_overview(
    actor: Session = Depends(require_actor),
    db: DbSession = Depends(db_session),
):
    """Operational counts only; never expose behavioral feature vectors."""
    require_admin(actor, db)
    now = datetime.now(timezone.utc)
    sessions = db.scalars(select(Session)).all()
    enrollments = db.scalars(select(EnrollmentRun)).all()
    return {
        "active_sessions": sum(
            session.revoked_at is None and session.expires_at > now for session in sessions
        ),
        "pending_challenges": sum(
            session.state == SessionState.CHALLENGE_REQUIRED for session in sessions
        ),
        "restricted_or_revoked_sessions": sum(
            session.state in {SessionState.RESTRICTED, SessionState.REVOKED}
            for session in sessions
        ),
        "completed_research_enrollments": sum(
            run.status == "completed" and not run.non_research_test for run in enrollments
        ),
        "completed_non_research_tests": sum(
            run.status == "completed" and run.non_research_test for run in enrollments
        ),
        "data_notice": "Operational counts only. Local non-research tests are not study data.",
    }


@app.get("/api/v1/admin/reports/overview")
def admin_report_overview(
    from_time: datetime | None = None,
    to_time: datetime | None = None,
    actor: Session = Depends(require_actor),
    db: DbSession = Depends(db_session),
):
    """Return aggregate operational evidence only, never behavioural feature vectors."""
    require_admin(actor, db)
    if (from_time and from_time.tzinfo is None) or (to_time and to_time.tzinfo is None):
        raise HTTPException(422, "report times must include a timezone")
    if from_time and to_time and from_time > to_time:
        raise HTTPException(422, "report start must not be after report end")
    decision_query = select(AuthorizationDecision.outcome, func.count()).group_by(
        AuthorizationDecision.outcome
    )
    risk_query = select(RiskAssessment.risk_band, func.count()).group_by(
        RiskAssessment.risk_band
    )
    audit_query = select(func.count()).select_from(AuditEvent)
    if from_time:
        decision_query = decision_query.where(AuthorizationDecision.created_at >= from_time)
        risk_query = risk_query.where(RiskAssessment.created_at >= from_time)
        audit_query = audit_query.where(AuditEvent.created_at >= from_time)
    if to_time:
        decision_query = decision_query.where(AuthorizationDecision.created_at <= to_time)
        risk_query = risk_query.where(RiskAssessment.created_at <= to_time)
        audit_query = audit_query.where(AuditEvent.created_at <= to_time)
    return {
        "window": {"from": from_time, "to": to_time},
        "authorization_outcomes": dict(db.execute(decision_query).all()),
        "risk_bands": dict(db.execute(risk_query).all()),
        "audit_event_count": db.scalar(audit_query) or 0,
        "data_notice": "Aggregate operational evidence only; behavioural feature vectors are excluded.",
    }


@app.get("/api/v1/admin/sessions")
def admin_sessions(
    offset: int = 0,
    limit: int = 25,
    actor: Session = Depends(require_actor),
    db: DbSession = Depends(db_session),
):
    require_admin(actor, db)
    if offset < 0 or not 1 <= limit <= 100:
        raise HTTPException(422, "invalid pagination")
    rows = db.execute(
        select(Session, User.pseudonym, User.role)
        .join(User, User.id == Session.user_id)
        .order_by(Session.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return {
        "items": [
            {
                "id": session.id,
                "pseudonym": pseudonym,
                "role": role,
                "state": session.state,
                "auth_strength": session.auth_strength,
                "expires_at": session.expires_at,
                "revoked_at": session.revoked_at,
            }
            for session, pseudonym, role in rows
        ],
        "offset": offset,
        "limit": limit,
    }


@app.get("/api/v1/admin/audit")
def admin_audit(
    offset: int = 0,
    limit: int = 25,
    event_type: str | None = None,
    from_time: datetime | None = None,
    to_time: datetime | None = None,
    actor: Session = Depends(require_actor),
    db: DbSession = Depends(db_session),
):
    require_admin(actor, db)
    if offset < 0 or not 1 <= limit <= 100:
        raise HTTPException(422, "invalid pagination")
    if (from_time and from_time.tzinfo is None) or (to_time and to_time.tzinfo is None):
        raise HTTPException(422, "audit times must include a timezone")
    if from_time and to_time and from_time > to_time:
        raise HTTPException(422, "audit start must not be after audit end")
    query = select(AuditEvent).order_by(AuditEvent.created_at.desc())
    if event_type:
        query = query.where(AuditEvent.event_type == event_type[:80])
    if from_time:
        query = query.where(AuditEvent.created_at >= from_time)
    if to_time:
        query = query.where(AuditEvent.created_at <= to_time)
    events = db.scalars(query.offset(offset).limit(limit)).all()
    return {
        "items": [
            {
                "id": event.id,
                "created_at": event.created_at,
                "event_type": event.event_type,
                "correlation_id": event.correlation_id,
                "payload": event.payload,
            }
            for event in events
        ],
        "offset": offset,
        "limit": limit,
    }


@app.get("/api/v1/admin/models")
def admin_models(
    offset: int = 0,
    limit: int = 25,
    actor: Session = Depends(require_actor),
    db: DbSession = Depends(db_session),
):
    require_admin(actor, db)
    if offset < 0 or not 1 <= limit <= 100:
        raise HTTPException(422, "invalid pagination")
    rows = db.execute(
        select(ModelVersion, User.pseudonym)
        .join(User, User.id == ModelVersion.user_id)
        .order_by(ModelVersion.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return {
        "items": [
            {
                "id": model.id,
                "pseudonym": pseudonym,
                "model_type": model.model_type,
                "lifecycle_state": model.lifecycle_state,
                "feature_schema_version": model.feature_schema_version,
                "training_manifest": model.training_manifest,
                "validation_summary": model.validation_summary,
                "created_at": model.created_at,
            }
            for model, pseudonym in rows
        ],
        "offset": offset,
        "limit": limit,
    }


@app.post("/api/v1/auth/logout")
def logout(
    request: Request,
    actor: Session = Depends(require_actor),
    _: None = Depends(require_csrf),
    db: DbSession = Depends(db_session),
):
    actor.state = SessionState.REVOKED
    actor.revoked_at = datetime.now(timezone.utc)
    actor.revoked_reason = "user_logout"
    actor.state_version += 1
    db.add(AuditEvent(correlation_id=correlation_id(request), actor_user_id=actor.user_id, event_type="logout", payload={}))
    db.commit()
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie("zt_session", path="/")
    response.delete_cookie("zt_csrf", path="/")
    return response


@app.post("/api/v1/policy/evaluate")
def evaluate_policy(body: PolicyEvaluateIn):
    return decide_policy(PolicyInput(**body.model_dump())).__dict__


@app.post("/api/v1/behavior/windows", status_code=201)
def submit_window(
    body: BehaviorWindowIn,
    request: Request,
    actor: Session = Depends(require_actor),
    _: None = Depends(require_csrf),
    __: None = Depends(enforce_behavior_window_rate_limit),
    db: DbSession = Depends(db_session),
):
    if (
        body.measured_at.tzinfo is None
        or abs((datetime.now(timezone.utc) - body.measured_at).total_seconds())
        > cfg.max_window_age_seconds
    ):
        raise HTTPException(422, "window timestamp outside accepted range")
    if "clock_invalid" in body.quality_flags:
        raise HTTPException(422, "invalid client clock order")
    if body.counts.get("key_events", 0) + body.counts.get("pointer_events", 0) < 5:
        quality, band, reasons = (
            0.0,
            RiskBand.INSUFFICIENT_EVIDENCE,
            ["minimum_events_not_met"],
        )
    else:
        active_model = db.scalar(select(ModelVersion).where(ModelVersion.user_id == actor.user_id, ModelVersion.lifecycle_state == "active").order_by(ModelVersion.created_at.desc()))
        if not active_model:
            quality, band, reasons = 1.0, RiskBand.INSUFFICIENT_EVIDENCE, ["no_approved_model"]
        else:
            try:
                artifact = load_trusted_model(active_model.artifact_name, active_model.artifact_hash)
                score = anomaly_score(artifact["pipeline"], body.features)
                thresholds = active_model.validation_summary
                if score >= float(thresholds["revoke_threshold"]):
                    band = RiskBand.REVOKE
                elif score >= float(thresholds["restrict_threshold"]):
                    band = RiskBand.RESTRICT
                elif score >= float(thresholds["challenge_threshold"]):
                    band = RiskBand.CHALLENGE
                else:
                    band = RiskBand.LOW
                quality, reasons = 1.0, ["approved_model_score", f"model:{active_model.id}"]
            except (ValueError, KeyError, OSError):
                quality, band, reasons = 0.0, RiskBand.INSUFFICIENT_EVIDENCE, ["model_unavailable_or_invalid"]
    item = BehaviorWindow(
        event_id=str(body.event_id),
        user_id=actor.user_id,
        session_id=actor.id,
        task=body.task,
        window_seconds=body.window_seconds,
        feature_schema_version=body.feature_schema_version,
        features=body.features,
        counts=body.counts,
        quality_flags=body.quality_flags,
        # The server, never the browser, determines whether a local functional
        # test is eligible to influence a behavioural model.
        synthetic=cfg.local_demo_mode,
        measured_at=body.measured_at,
    )
    db.add(item)
    enrollment = db.scalar(
        select(EnrollmentRun)
        .where(
            EnrollmentRun.user_id == actor.user_id,
            EnrollmentRun.status == "in_progress",
        )
        .order_by(EnrollmentRun.started_at.desc())
    )
    if enrollment and quality == 1.0 and "ok" in body.quality_flags:
        enrollment.usable_windows += 1
        # A run created before a local upgrade is still a local functional test.
        enrollment.non_research_test = enrollment.non_research_test or cfg.local_demo_mode
        if enrollment.usable_windows >= 5:
            enrollment.status = "completed"
            enrollment.completed_at = datetime.now(timezone.utc)
    user = db.get(User, actor.user_id)
    next_state = state_after_risk(
        actor.state,
        band,
        enrolled=user.enrollment_state == "active",
    )
    if next_state != actor.state:
        previous_state = actor.state
        actor.state = next_state
        actor.state_version += 1
        if next_state == SessionState.REVOKED:
            actor.revoked_at = datetime.now(timezone.utc)
            actor.revoked_reason = "extreme_correlated_risk"
        db.add(
            AuditEvent(
                correlation_id=correlation_id(request),
                actor_user_id=actor.user_id,
                event_type="risk_session_transition",
                payload={
                    "previous_state": previous_state,
                    "new_state": next_state,
                    "risk_band": band,
                },
            )
        )
    db.add(
        RiskAssessment(
            user_id=actor.user_id,
            session_id=actor.id,
            score=score if "score" in locals() else None,
            risk_band=band,
            reason_codes=reasons,
            quality_score=quality,
        )
    )
    db.add(
        AuditEvent(
            correlation_id=correlation_id(request),
            actor_user_id=actor.user_id,
            event_type="behavior_window_received",
            payload={
                "event_id": str(body.event_id),
                "quality": quality,
                "non_research_test": cfg.local_demo_mode,
            },
        )
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="replayed behavioral window")
    return {
        "accepted": True,
        "risk_band": band,
        "quality": quality,
        "enrollment_usable_windows": enrollment.usable_windows if enrollment else None,
        "training_eligible": not cfg.local_demo_mode,
        "session_state": actor.state,
    }


@app.post("/api/v1/models/train", status_code=201)
def train_model(
    body: ModelTrainIn,
    actor: Session = Depends(require_actor),
    _: None = Depends(require_csrf),
    db: DbSession = Depends(db_session),
):
    if cfg.local_demo_mode:
        raise HTTPException(409, "model training is disabled in local demo mode")
    consent = db.scalar(
        select(ConsentRecord).where(
            ConsentRecord.user_id == actor.user_id,
            ConsentRecord.active.is_(True),
        )
    )
    if not consent:
        raise HTTPException(403, "active behavioral research consent is required")
    completed_enrollment = db.scalar(
        select(EnrollmentRun).where(
            EnrollmentRun.user_id == actor.user_id,
            EnrollmentRun.status == "completed",
            EnrollmentRun.non_research_test.is_(False),
        )
    )
    if not completed_enrollment:
        raise HTTPException(
            422,
            "a completed non-demo research enrollment is required before training",
        )
    windows = db.scalars(select(BehaviorWindow).where(BehaviorWindow.user_id == actor.user_id).order_by(BehaviorWindow.measured_at)).all()
    usable = [window for window in windows if "ok" in window.quality_flags and not window.synthetic]
    if len(usable) < 5:
        raise HTTPException(422, "at least five non-synthetic, usable windows are required")
    try:
        split = session_grouped_split({window.session_id for window in usable})
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    training_windows = [window for window in usable if window.session_id in split.train]
    if len(training_windows) < 5:
        raise HTTPException(
            422,
            "at least five usable windows are required in the training-session split",
        )
    pipeline = train_pipeline(body.model_type, [window.features for window in training_windows])
    stored = save_trusted_model(pipeline, actor.user_id, body.model_type)
    model = ModelVersion(
        user_id=actor.user_id,
        model_type=body.model_type,
        artifact_name=stored["artifact"],
        artifact_hash=stored["sha256"],
        feature_schema_version=stored["schema"],
        training_manifest={
            "usable_windows": len(usable),
            "training_windows": len(training_windows),
            "synthetic": False,
            "split_seed": 42,
            "split_manifest": split.manifest(),
        },
        validation_summary={"status": "pending_session_grouped_evaluation"},
    )
    db.add(model)
    db.flush()
    db.add(AuditEvent(correlation_id="model-train", actor_user_id=actor.user_id, event_type="model_candidate_created", payload={"model_id": model.id, "model_type": body.model_type, "windows": len(usable)}))
    db.commit()
    return {"id": model.id, "lifecycle_state": model.lifecycle_state, "training_manifest": model.training_manifest}


@app.post("/api/v1/models/{model_id}/evaluate")
def evaluate_model(
    model_id: UUID,
    body: ModelEvaluateIn,
    actor: Session = Depends(require_actor),
    _: None = Depends(require_csrf),
    db: DbSession = Depends(db_session),
):
    """Evaluate only held-out sessions; genuine-only data cannot yield impostor metrics."""
    require_admin(actor, db)
    model = db.get(ModelVersion, str(model_id))
    if not model or model.lifecycle_state != "candidate":
        raise HTTPException(409, "candidate model required")
    manifest = model.training_manifest.get("split_manifest", {})
    try:
        train_sessions = set(manifest["train_sessions"])
        validation_sessions = set(manifest["validation_sessions"])
        test_sessions = set(manifest["test_sessions"])
        assert_session_disjoint(train_sessions, validation_sessions, test_sessions)
        if not train_sessions or not validation_sessions or not test_sessions:
            raise ValueError("all split partitions must be non-empty")
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(409, "candidate lacks a valid session-grouped training manifest") from exc
    if body.split_seed != model.training_manifest.get("split_seed"):
        raise HTTPException(409, "evaluation must use the candidate training split seed")
    windows = db.scalars(
        select(BehaviorWindow)
        .where(
            BehaviorWindow.user_id == model.user_id,
            BehaviorWindow.synthetic.is_(False),
        )
        .order_by(BehaviorWindow.measured_at)
    ).all()
    usable = [window for window in windows if "ok" in window.quality_flags]
    validation = [window.features for window in usable if window.session_id in validation_sessions]
    test = [window.features for window in usable if window.session_id in test_sessions]
    try:
        artifact = load_trusted_model(model.artifact_name, model.artifact_hash)
        evaluation = {
            "status": "evaluated_session_grouped",
            "split_seed": body.split_seed,
            "split_manifest": manifest,
            "validation_score_distribution": score_distribution(artifact["pipeline"], validation),
            "test_score_distribution": score_distribution(artifact["pipeline"], test),
            "metrics_available": False,
            "metrics_reason": "genuine-only held-out data cannot establish impostor-positive metrics",
        }
    except (ValueError, OSError, KeyError) as exc:
        raise HTTPException(409, "candidate artifact or held-out evaluation data is unavailable") from exc
    model.validation_summary = evaluation
    db.add(
        AuditEvent(
            correlation_id="model-evaluate",
            actor_user_id=actor.user_id,
            event_type="model_session_grouped_evaluated",
            payload={"model_id": model.id, "validation_windows": len(validation), "test_windows": len(test)},
        )
    )
    db.commit()
    return evaluation


@app.post("/api/v1/models/{model_id}/promote")
def promote_model(
    model_id: UUID,
    body: ModelPromoteIn,
    actor: Session = Depends(require_actor),
    _: None = Depends(require_csrf),
    db: DbSession = Depends(db_session),
):
    require_admin(actor, db)
    model = db.get(ModelVersion, str(model_id))
    if not model or model.lifecycle_state != "candidate":
        raise HTTPException(409, "candidate model required")
    if model.validation_summary.get("status") != "evaluated_session_grouped":
        raise HTTPException(409, "server-side session-grouped evaluation required before promotion")
    prior = db.scalars(select(ModelVersion).where(ModelVersion.user_id == model.user_id, ModelVersion.lifecycle_state == "active")).all()
    for previous in prior:
        previous.lifecycle_state = "retired"
    model.lifecycle_state = "active"
    model.validation_summary = {
        **model.validation_summary,
        "promotion_authorization": body.model_dump(),
    }
    model.promoted_at = datetime.now(timezone.utc)
    db.add(AuditEvent(correlation_id="model-promote", actor_user_id=actor.user_id, event_type="model_promoted", payload={"model_id": model.id, "validation_manifest": body.validation_manifest}))
    db.commit()
    return {"id": model.id, "lifecycle_state": model.lifecycle_state}


@app.post("/api/v1/reports/export", status_code=201)
def create_research_manifest_export(
    body: ExportRequestIn,
    actor: Session = Depends(require_actor),
    _: None = Depends(require_csrf),
    db: DbSession = Depends(db_session),
):
    """Create a pseudonymous manifest for participants with active export consent."""
    require_admin(actor, db)
    eligible_user_ids = set(
        db.scalars(
            select(ConsentRecord.user_id).where(
                ConsentRecord.active.is_(True),
                ConsentRecord.export_eligible.is_(True),
            )
        ).all()
    )
    users = db.scalars(
        select(User).where(User.id.in_(eligible_user_ids), User.role == "participant")
    ).all()
    windows = db.scalars(
        select(BehaviorWindow).where(
            BehaviorWindow.user_id.in_(eligible_user_ids),
            BehaviorWindow.synthetic.is_(False),
        )
    ).all()
    counts: dict[str, int] = {}
    for window in windows:
        counts[window.user_id] = counts.get(window.user_id, 0) + 1
    job = ExportJob(
        requested_by=actor.user_id,
        status="creating",
        export_kind=body.export_kind,
        filters={"synthetic": False, "active_export_consent": True},
        consent_checked=True,
    )
    db.add(job)
    db.flush()
    rows = [
        {
            "pseudonym": user.pseudonym,
            "enrollment_state": user.enrollment_state,
            "eligible_non_synthetic_window_count": counts.get(user.id, 0),
            "data_classification": "consent-eligible-research-metadata",
        }
        for user in users
    ]
    try:
        artifact = write_research_manifest(job.id, rows)
    except OSError as exc:
        db.rollback()
        raise HTTPException(503, "export storage unavailable") from exc
    job.status = "completed"
    job.artifact_name = str(artifact["artifact_name"])
    job.artifact_hash = str(artifact["artifact_hash"])
    job.row_count = int(artifact["row_count"])
    db.add(
        AuditEvent(
            correlation_id="research-export",
            actor_user_id=actor.user_id,
            event_type="research_export_completed",
            payload={"export_job_id": job.id, "kind": job.export_kind, "row_count": job.row_count},
        )
    )
    db.commit()
    return {
        "id": job.id,
        "status": job.status,
        "export_kind": job.export_kind,
        "row_count": job.row_count,
        "consent_checked": job.consent_checked,
        "download_path": f"/api/v1/reports/exports/{job.id}/download",
    }


@app.get("/api/v1/reports/exports/{job_id}")
def get_export_job(
    job_id: UUID,
    actor: Session = Depends(require_actor),
    db: DbSession = Depends(db_session),
):
    require_admin(actor, db)
    job = db.get(ExportJob, str(job_id))
    if not job:
        raise HTTPException(404, "export job not found")
    return {
        "id": job.id,
        "status": job.status,
        "export_kind": job.export_kind,
        "row_count": job.row_count,
        "consent_checked": job.consent_checked,
        "download_available": bool(job.artifact_name and job.artifact_hash),
    }


@app.get("/api/v1/reports/exports/{job_id}/download")
def download_export(
    job_id: UUID,
    actor: Session = Depends(require_actor),
    db: DbSession = Depends(db_session),
):
    require_admin(actor, db)
    job = db.get(ExportJob, str(job_id))
    if not job or job.status != "completed" or not job.artifact_name or not job.artifact_hash:
        raise HTTPException(404, "completed export not found")
    try:
        artifact = load_export(job.artifact_name, job.artifact_hash)
    except ValueError as exc:
        raise HTTPException(409, "export artifact integrity check failed") from exc
    return FileResponse(artifact, media_type="text/csv", filename=job.artifact_name)


@app.post("/api/v1/sessions/{session_id}/revoke")
def revoke_session(
    session_id: UUID,
    body: RevokeIn,
    request: Request,
    actor: Session = Depends(require_actor),
    _: None = Depends(require_csrf),
    db: DbSession = Depends(db_session),
):
    if not is_admin(actor, db) and str(session_id) != actor.id:
        raise HTTPException(403, "only an admin may revoke another session")
    target = db.get(Session, str(session_id))
    if not target:
        raise HTTPException(404, "session not found")
    target.state, target.revoked_at, target.revoked_reason, target.state_version = (
        SessionState.REVOKED,
        datetime.now(timezone.utc),
        body.reason,
        target.state_version + 1,
    )
    db.add(
        AuditEvent(
            correlation_id=correlation_id(request),
            actor_user_id=actor.user_id,
            event_type="session_revoked",
            payload={"target": str(session_id), "reason": body.reason},
        )
    )
    db.commit()
    return {
        "session_id": str(session_id),
        "state": target.state,
        "state_version": target.state_version,
    }


@app.post("/internal/v1/authz/check", dependencies=[Depends(require_internal)])
def authz_check(body: AuthzCheck, db: DbSession = Depends(db_session)):
    session = db.get(Session, str(body.session_id))
    if (
        not session
        or session.revoked_at
        or session.expires_at <= datetime.now(timezone.utc)
    ):
        authorization = AuthorizationDecision(
            request_id=str(uuid4()),
            session_id=session.id if session else None,
            resource_path=body.resource,
            policy_version="python-domain-v1",
            outcome="deny",
            reason="session_not_active",
            evidence={
                "session_found": bool(session),
                "session_state": session.state if session else SessionState.UNAUTHENTICATED,
                "revoked": bool(session and session.revoked_at),
            },
        )
        db.add(authorization)
        db.flush()
        db.add(
            EnforcementAction(
                decision_id=authorization.id,
                expected_response="deny",
                actual_response="deny",
                pep="envoy-ext-authz",
            )
        )
        db.add(
            AuditEvent(
                correlation_id="envoy",
                actor_user_id=session.user_id if session else None,
                event_type="gateway_authorization",
                payload={
                    "resource": body.resource,
                    "allow": False,
                    "action": "revoke",
                    "reason": "session_not_active",
                },
            )
        )
        db.commit()
        return {"allow": False, "action": "revoke", "reason": "session_not_active"}
    user = db.get(User, session.user_id)
    consent = db.scalar(
        select(ConsentRecord)
        .where(ConsentRecord.user_id == session.user_id, ConsentRecord.active.is_(True))
        .order_by(ConsentRecord.created_at.desc())
    )
    latest = db.scalar(
        select(RiskAssessment)
        .where(RiskAssessment.session_id == session.id)
        .order_by(RiskAssessment.created_at.desc())
    )
    decision = decide_policy(
        PolicyInput(
            session_state=session.state,
            role=user.role,
            resource=body.resource,
            auth_strength=session.auth_strength,
            risk_band=latest.risk_band if latest else RiskBand.INSUFFICIENT_EVIDENCE,
            consent_active=bool(consent),
            enrolled=user.enrollment_state == "active",
        )
    )
    db.add(
        AuditEvent(
            correlation_id="envoy",
            actor_user_id=user.id,
            event_type="gateway_authorization",
            payload={"resource": body.resource, **decision.__dict__},
        )
    )
    authorization = AuthorizationDecision(
        request_id=str(uuid4()),
        session_id=session.id,
        resource_path=body.resource,
        policy_version="python-domain-v1",
        outcome="allow" if decision.allow else "deny",
        reason=decision.reason,
        evidence={
            "session_state": session.state,
            "role": user.role,
            "auth_strength": session.auth_strength,
            "risk_band": latest.risk_band if latest else RiskBand.INSUFFICIENT_EVIDENCE,
            "consent_active": bool(consent),
            "enrolled": user.enrollment_state == "active",
        },
    )
    db.add(authorization)
    db.flush()
    db.add(
        EnforcementAction(
            decision_id=authorization.id,
            expected_response="allow" if decision.allow else "deny",
            actual_response="allow" if decision.allow else "deny",
            pep="envoy-ext-authz",
        )
    )
    db.commit()
    return decision.__dict__


@app.get("/api/v1/sessions/{session_id}")
def get_session(
    session_id: UUID,
    actor: Session = Depends(require_actor),
    db: DbSession = Depends(db_session),
):
    if str(session_id) != actor.id and not is_admin(actor, db):
        raise HTTPException(403, "forbidden")
    target = db.get(Session, str(session_id))
    if not target:
        raise HTTPException(404, "not found")
    return {
        "id": target.id,
        "state": target.state,
        "auth_strength": target.auth_strength,
        "expires_at": target.expires_at,
    }
