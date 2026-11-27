import os
import secrets
from datetime import time

from dotenv import load_dotenv

load_dotenv()


def _bool(nome, padrao=False):
    return os.getenv(nome, str(padrao)).strip().lower() in ("1", "true", "yes", "sim")


def _hora(nome, padrao):
    h, m = os.getenv(nome, padrao).split(":")
    return time(int(h), int(m))


class Config:
    APP_ENV = os.getenv("APP_ENV", "development")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///lab_atendimento.db")
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 1800}
    JSON_SORT_KEYS = False
    # Em produção o segredo é obrigatório (validado em create_app); em dev é efêmero.
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or secrets.token_urlsafe(48)
    JWT_SECRET_FROM_ENV = bool(os.getenv("JWT_SECRET_KEY"))
    JWT_EXPIRES_MINUTES = int(os.getenv("JWT_EXPIRES_MINUTES", "60"))
    TIMEZONE_OFFSET_HOURS = -3
    EXPEDIENTE_INICIO = _hora("EXPEDIENTE_INICIO", "07:00")
    EXPEDIENTE_FIM = _hora("EXPEDIENTE_FIM", "17:00")
    IGNORAR_EXPEDIENTE = _bool("IGNORAR_EXPEDIENTE")
    TAXA_DESCARTE = float(os.getenv("TAXA_DESCARTE", "0.05"))
    ENABLE_SIMULATION = _bool("ENABLE_SIMULATION", True)
    CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
    LOGIN_MAX_TENTATIVAS = 5
    LOGIN_BLOQUEIO_SEG = 300
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    SEED_PASSWORD = os.getenv("SEED_PASSWORD", "Lab@2026!")
