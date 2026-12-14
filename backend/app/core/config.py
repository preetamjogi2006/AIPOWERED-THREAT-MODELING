from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Optional full connection string (used by Railway/Render/cloud MySQL providers)
    DATABASE_URL: str = ""
    MYSQL_URL: str = ""

    # Database
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_NAME: str = "securaembed_cctv"
    DB_USER: str = "root"
    DB_PASSWORD: str = ""

    # JWT
    SECRET_KEY: str = "CHANGE-THIS-IN-PRODUCTION-securaembed-secret-key-32"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # OpenAI
    OPENAI_API_KEY: str = ""

    # Email
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM: str = "SecuraEmbed <noreply@securaembed.local>"

    # SMS (Twilio)
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""

    # Admin contact
    ADMIN_EMAIL: str = ""
    ADMIN_PHONE: str = ""

    # Reports
    REPORTS_DIR: str = "../reports"

    # Frontend & CORS
    FRONTEND_URL: str = "http://localhost:5173"
    CORS_ORIGINS: str = ""

    # Credential encryption
    CREDENTIAL_ENCRYPTION_KEY: str = ""

    @property
    def SQLALCHEMY_DATABASE_URL(self) -> str:
        raw_url = (self.DATABASE_URL or self.MYSQL_URL).strip()
        if raw_url:
            if raw_url.startswith("postgres://"):
                return raw_url.replace("postgres://", "postgresql+psycopg2://", 1)
            if raw_url.startswith("postgresql://"):
                return raw_url.replace("postgresql://", "postgresql+psycopg2://", 1)
            if raw_url.startswith("mysql://"):
                return raw_url.replace("mysql://", "mysql+pymysql://", 1)
            if raw_url.startswith("mariadb://"):
                return raw_url.replace("mariadb://", "mysql+pymysql://", 1)
            return raw_url
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
            f"?charset=utf8mb4"
        )

    @property
    def cors_origins_list(self) -> list[str]:
        origins = ["http://localhost:5173", "http://localhost:3000"]
        for raw in (self.FRONTEND_URL, self.CORS_ORIGINS):
            for item in raw.split(","):
                cleaned = item.strip().rstrip("/")
                if cleaned and cleaned not in origins:
                    origins.append(cleaned)
        return origins

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
