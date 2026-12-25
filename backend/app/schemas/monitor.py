from datetime import datetime
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl, field_validator

from app.services.notifications.slack import valid_webhook


class MonitorInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    url: HttpUrl
    interval_seconds: int = Field(default=60, ge=15, le=86400)
    timeout_ms: int = Field(default=2000, ge=250, le=10000)
    expected_status: int = Field(default=200, ge=100, le=599)
    failure_threshold: int = Field(default=2, ge=1, le=10)
    enabled: bool = True
    public: bool = False
    slack_webhook: str | None = Field(default=None, max_length=500)
    alert_email: EmailStr | None = None
    certificate_warning_days: int = Field(default=14, ge=1, le=90)

    @field_validator("url")
    @classmethod
    def validate_url(cls, url):
        parsed = urlsplit(str(url))
        if parsed.username is not None or parsed.password is not None or parsed.fragment:
            raise ValueError("Use an HTTP(S) URL without credentials or a fragment")
        return url

    @field_validator("slack_webhook")
    @classmethod
    def validate_webhook(cls, webhook):
        if webhook is not None and not valid_webhook(webhook):
            raise ValueError("Use a Slack incoming webhook URL")
        return webhook


class MonitorView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    url: str
    interval_seconds: int
    timeout_ms: int
    expected_status: int
    failure_threshold: int
    enabled: bool
    public: bool
    alert_email: str | None
    certificate_warning_days: int
    certificate_expires_at: datetime | None
    status: str
    last_checked_at: datetime | None
    slack_configured: bool = False


class CheckView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    checked_at: datetime
    success: bool
    status_code: int | None
    latency_ms: int | None
    error: str | None


class IncidentView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    started_at: datetime
    resolved_at: datetime | None
    reason: str
    resolution: str | None


class NotificationView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    channel: str
    message: str
    state: str
    created_at: datetime
    delivered_at: datetime | None
    last_error: str | None
