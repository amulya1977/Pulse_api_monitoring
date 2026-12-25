from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = ""
    postgres_password: str = "pulse_local_dev"
    redis_url: str = "redis://redis:6379/0"
    cookie_secure: bool = False
    allow_registration: bool = True
    demo_enabled: bool = False
    demo_url: str = "http://api:8000/api/demo/health"
    resend_api_key: str = ""
    resend_from_email: str = ""


settings = Settings()
