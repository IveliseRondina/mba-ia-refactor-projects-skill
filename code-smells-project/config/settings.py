import os
import secrets


class Config:
    APP_VERSION = "1.0.0"
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "5000"))
    DATABASE_PATH = os.getenv("DATABASE_PATH", "loja.db")


VALID_CATEGORIES = (
    "informatica",
    "moveis",
    "vestuario",
    "geral",
    "eletronicos",
    "livros",
)

VALID_ORDER_STATUSES = (
    "pendente",
    "aprovado",
    "enviado",
    "entregue",
    "cancelado",
)

PRODUCT_NAME_MIN_LENGTH = 2
PRODUCT_NAME_MAX_LENGTH = 200

DISCOUNT_TIERS = (
    (10000.0, 0.10),
    (5000.0, 0.05),
    (1000.0, 0.02),
)
