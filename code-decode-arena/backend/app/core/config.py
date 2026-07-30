from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Code Decode Arena"
    app_env: str = "development"
    debug: bool = True
    api_prefix: str = "/api"
    cors_origins: str = "http://localhost:5173"

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/code_decode_arena"

    jwt_secret_key: str = "change-me-to-a-long-random-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    cookie_secure: bool = False
    cookie_samesite: str = "lax"
    cookie_domain: str | None = None

    admin_email: str = "admin@example.com"
    admin_password: str = "AdminPass123!"
    admin_name: str = "Arena Admin"

    contest_duration_minutes: int = 180

    judge_python: str = "python"
    judge_gpp: str = "g++"
    judge_javac: str = "javac"
    judge_java: str = "java"
    judge_temp_dir: str | None = None
    judge_default_time_limit_ms: int = 2000
    judge_default_memory_limit_mb: int = 256

    rate_limit_auth: str = "10/minute"
    rate_limit_run: str = "30/minute"
    rate_limit_submit: str = "20/minute"
    rate_limit_enabled: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
