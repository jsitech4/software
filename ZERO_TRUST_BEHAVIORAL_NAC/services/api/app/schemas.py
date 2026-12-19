from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator

FEATURE_SCHEMA_VERSION = "behavior-v1"
FEATURE_NAMES = (
    "key_hold_mean_ms",
    "key_interval_mean_ms",
    "pointer_velocity_mean",
    "pointer_acceleration_mean",
    "direction_change_rate",
    "click_duration_mean_ms",
    "wheel_magnitude_mean",
    "focus_loss_count",
    "navigation_count",
)


class BehaviorWindowIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: UUID
    measured_at: datetime
    window_seconds: Literal[30, 60]
    task: Literal["typing", "editing", "navigation", "cursor_scroll"]
    feature_schema_version: Literal["behavior-v1"]
    features: dict[str, Annotated[float, Field(ge=0, le=10_000_000)]]
    counts: dict[str, Annotated[int, Field(ge=0, le=100_000)]]
    quality_flags: list[
        Literal["ok", "insufficient_events", "focus_lost", "clock_invalid"]
    ]

    @field_validator("features")
    @classmethod
    def exact_feature_schema(cls, value: dict[str, float]) -> dict[str, float]:
        if set(value) != set(FEATURE_NAMES):
            raise ValueError("feature schema must exactly match behavior-v1")
        return value


class AuthzCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: UUID
    resource: str
    method: str


class RevokeIn(BaseModel):
    reason: Annotated[str, Field(min_length=3, max_length=240)]


class PolicyEvaluateIn(BaseModel):
    session_state: str
    role: str
    resource: str
    auth_strength: int = Field(ge=0, le=3)
    risk_band: str
    consent_active: bool
    enrolled: bool


class ConsentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scopes: list[Literal["behavioral-research", "security-monitoring"]] = Field(min_length=1, max_length=2)
    export_eligible: bool = False


class DeviceRegistrationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enrollment_label: Annotated[str, Field(min_length=3, max_length=96, pattern=r"^[A-Za-z0-9_.-]+$")]
    context: dict[str, Annotated[str, Field(min_length=1, max_length=80)]] = Field(max_length=8)

    @field_validator("context")
    @classmethod
    def permitted_context_only(cls, value: dict[str, str]) -> dict[str, str]:
        allowed = {"browser_family", "browser_major", "platform_family", "screen_class", "timezone"}
        if not set(value).issubset(allowed):
            raise ValueError("device context contains unsupported or sensitive fields")
        return value


class EnrollmentStartIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    device_context: dict[str, Annotated[str, Field(min_length=1, max_length=80)]] = Field(max_length=8)


class ModelTrainIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_type: Literal["isolation_forest", "one_class_svm", "robust_distance"]


class ModelEvaluateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    split_seed: int = Field(default=42, ge=0, le=2_147_483_647)


class ModelPromoteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    challenge_threshold: float = Field(ge=-1_000_000, le=1_000_000)
    restrict_threshold: float = Field(ge=-1_000_000, le=1_000_000)
    revoke_threshold: float = Field(ge=-1_000_000, le=1_000_000)
    validation_manifest: dict[str, str | int | float] = Field(min_length=1, max_length=20)

    @field_validator("revoke_threshold")
    @classmethod
    def threshold_shape(cls, value: float, info):
        restrict = info.data.get("restrict_threshold")
        challenge = info.data.get("challenge_threshold")
        if restrict is not None and challenge is not None and not challenge < restrict < value:
            raise ValueError("thresholds must be strictly increasing")
        return value


class ExportRequestIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    export_kind: Literal["research_manifest"]
