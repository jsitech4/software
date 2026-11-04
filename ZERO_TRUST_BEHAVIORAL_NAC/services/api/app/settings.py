from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite:///./ztbnac.db"
    internal_authz_token: str = Field(
        default="development-only-change-me", min_length=16
    )
    session_signing_secret: str = Field(
        default="development-only-change-me-change", min_length=24
    )
    max_window_age_seconds: int = 180
    public_origin: str = "http://localhost"
    keycloak_internal_url: str = "http://keycloak:8080/idp"
    keycloak_public_url: str = "http://localhost/idp"
    keycloak_realm: str = "zero-trust-nac"
    keycloak_client_id: str = "participant-bff"
    session_hours: int = Field(default=8, ge=1, le=24)
    oidc_attempt_minutes: int = Field(default=10, ge=1, le=15)
    cookie_secure: bool = False
    # Development Compose sets this explicitly. This must remain false unless a
    # deployment is intentionally running a non-research functional test.
    local_demo_mode: bool = False


@lru_cache
def settings() -> Settings:
    return Settings()
