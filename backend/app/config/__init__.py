import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///apaarsetu.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-only-secret-change-me-please-32-bytes-min")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.getenv("ACCESS_TOKEN_MINUTES", "60")))
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(hours=12)
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB upload cap
    RATELIMIT_ENABLED = os.getenv("RATELIMIT_ENABLED", "true").lower() == "true"
    RATELIMIT_STORAGE_URI = "memory://"
    DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() == "true"

    # ---- Configurable business policy (documented assumptions) ----
    CONSENT_VERSION = "1.0"
    CONSENT_PURPOSE = "Link my APAAR ID to my academic record for AICTE student data verification"
    ADMISSION_CATEGORIES = ["General", "NRI", "OCI", "Foreign National", "Supernumerary"]
    INTAKE_COUNTED_CATEGORIES = ["General", "NRI"]                         # consume approved intake
    SUPERNUMERARY_CATEGORIES = ["Supernumerary", "OCI", "Foreign National"]  # counted vs supernumerary seats
    ENROLMENT_SPIKE_PCT = 30
    FOREIGN_SHARE_PCT = 15
    REPEAT_DUPLICATE_THRESHOLD = 3
