"""
Application configuration.

Loads environment variables into a typed, validated Settings object.
Fails fast at import time if required variables are missing.
"""

from functools import lru_cache
from typing import Final, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# Constants — never hardcode these in business logic.
DEFAULT_API_VERSION: Final[str] = "v1"
DEFAULT_CORS: Final[str] = "http://localhost:5173,http://localhost:3000"
DEFAULT_COMMISSION_PERCENT: Final[int] = 10
DEFAULT_MIN_WITHDRAWAL: Final[int] = 2000


class Settings(BaseSettings):
    """
    Application settings, loaded from environment and .env file.

    Every field maps to a variable in .env. Missing required fields
    (like SECRET_KEY) will raise a ValidationError at import time.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---------- App ----------
    APP_NAME: str = "DeliveryApp"
    APP_ENV: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = True
    API_VERSION: str = DEFAULT_API_VERSION
    SECRET_KEY: str = Field(..., min_length=32)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=1440, ge=1)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=30, ge=1)

    # ---------- Database ----------
    DATABASE_URL: str = Field(..., min_length=1)
    DATABASE_POOL_SIZE: int = Field(default=5, ge=1)
    DATABASE_MAX_OVERFLOW: int = Field(default=10, ge=0)
    DATABASE_POOL_RECYCLE: int = Field(default=300, ge=60)
    DATABASE_ECHO: bool = False

    # ---------- CORS ----------
    CORS_ORIGINS: str = DEFAULT_CORS

    # ---------- Monnify ----------
    # ---------- Withdrawal / Monnify behavior ----------
    MONNIFY_API_KEY: str = ""
    MONNIFY_SECRET_KEY: str = ""
    MONNIFY_CONTRACT_CODE: str = ""
    MONNIFY_WALLET_ACCOUNT_NUMBER: str = ""
    MONNIFY_BASE_URL: str = "https://sandbox.monnify.com"
    MONNIFY_ENV: Literal["SANDBOX", "PRODUCTION"] = "SANDBOX"
    WITHDRAWAL_DRY_RUN: bool = False  # flip to False in dev if needed
    MONNIFY_WEBHOOK_SECRET: str = ""  # falls back to MONNIFY_SECRET_KEY if blank
    MONNIFY_TIMEOUT_SECONDS: int = 30
    TOPUP_DRY_RUN: bool = False
    BANK_VERIFY_DRY_RUN: bool = False
    MONNIFY_MFA_ENABLED: bool = True
    
    # ---------- RAG / AI ----------
    GEMINI_MODEL: str = "gemini-3.8-flash"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    GEMINI_API_KEY: str = ""
    CHROMA_DB_PATH: str = "./chroma_data"
    CHROMA_COLLECTION_NAME: str = "support_knowledge"
    RAG_TOP_K: int = 5     #Field(default=5, ge=1, le=20)
    RAG_MIN_RELEVANCE: float = 0.7     #Field(default=0.7, ge=0.0, le=1.0)

    # ---------- Delivery Confirmation ----------
    ENABLE_MANUAL_CONFIRMATION: bool = True
    ENABLE_QR_CONFIRMATION: bool = True
    QR_SECRET_SALT: str = Field(..., min_length=16)
    QR_VALIDITY_HOURS: int = Field(default=48, ge=1)

    # ---------- Business Rules ----------
    PLATFORM_COMMISSION_PERCENT: int = Field(default=DEFAULT_COMMISSION_PERCENT, ge=0, le=50)
    MIN_WITHDRAWAL_AMOUNT: int = Field(default=DEFAULT_MIN_WITHDRAWAL, ge=0)
    AUTO_CONFIRM_HOURS: int = Field(default=2, ge=1)
    ORDER_EXPIRY_MINUTES: int = Field(default=15, ge=1)

    # ---------- Platform Scope ----------
    COVERAGE_STATE: str = "Global"
    
        # Cloudinary
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""
    
    # ✅ Add these three lines for the OTP flow
    RESEND_API_KEY: str = ""
    ARKESEL_API_KEY: str = ""
    ARKESEL_SENDER_ID: str = "DeliveryApp"
    

    @field_validator("SECRET_KEY", "QR_SECRET_SALT")
    @classmethod
    def reject_placeholder_secrets(cls, value: str) -> str:
        """Reject obvious placeholders so they never reach production."""
        lowered = value.lower()
        if "change-me" in lowered or "replace-with" in lowered:
            raise ValueError(
                "Secret looks like a placeholder. Generate a real value with "
                "`python -c \"import secrets; print(secrets.token_urlsafe(64))\"`."
            )
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return a cached Settings instance.

    Loads .env once per process. Use this instead of instantiating Settings
    directly so tests can override with a fixture.
    """
    return Settings()
















# from functools import lru_cache
# from pydantic_settings import BaseSettings, SettingsConfigDict


# class Settings(BaseSettings):
#     """
#     Application settings, loaded from .env file.
#     Every field here maps to a variable in .env.
#     """

#     model_config = SettingsConfigDict(
#         env_file=".env",
#         env_file_encoding="utf-8",
#         case_sensitive=False,
#         extra="ignore",
#     )

#     # ---------- App ----------
#     APP_NAME: str = "DeliveryApp"
#     APP_ENV: str = "development"
#     DEBUG: bool = True
#     API_VERSION: str = "v1"
#     SECRET_KEY: str
#     ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
#     REFRESH_TOKEN_EXPIRE_DAYS: int = 30

#     # ---------- Database ----------
#     DATABASE_URL: str
#     DATABASE_POOL_SIZE: int = 5
#     DATABASE_MAX_OVERFLOW: int = 10

#     # ---------- CORS ----------
#     CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

#     @property
#     def cors_origins_list(self) -> list[str]:
#         return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

#     # ---------- Monnify ----------
#     MONNIFY_API_KEY: str = ""
#     MONNIFY_SECRET_KEY: str = ""
#     MONNIFY_CONTRACT_CODE: str = ""
#     MONNIFY_WALLET_ACCOUNT_NUMBER: str = ""
#     MONNIFY_BASE_URL: str = "https://sandbox.monnify.com"
#     MONNIFY_ENV: str = "SANDBOX"

#     # ---------- RAG / AI ----------
#     GEMINI_API_KEY: str = ""
#     CHROMA_DB_PATH: str = "./chroma_data"
#     CHROMA_COLLECTION_NAME: str = "support_knowledge"
#     RAG_TOP_K: int = 5
#     RAG_MIN_RELEVANCE: float = 0.7

#     # ---------- Delivery Confirmation ----------
#     ENABLE_MANUAL_CONFIRMATION: bool = True
#     ENABLE_QR_CONFIRMATION: bool = True
#     QR_SECRET_SALT: str
#     QR_VALIDITY_HOURS: int = 48

#     # ---------- Business Rules ----------
#     PLATFORM_COMMISSION_PERCENT: int = 10
#     MIN_WITHDRAWAL_AMOUNT: int = 2000
#     AUTO_CONFIRM_HOURS: int = 2
#     ORDER_EXPIRY_MINUTES: int = 15

#     # ---------- Platform Scope ----------
#     COVERAGE_STATE: str = "Ekiti"


# @lru_cache
# def get_settings() -> Settings:
#     """
#     Cached settings instance. Load .env once, reuse everywhere.
#     Call get_settings() to access configuration.
#     """
#     return Settings()


# settings = get_settings()