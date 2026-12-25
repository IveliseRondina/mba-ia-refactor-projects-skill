from config.settings import Config
from models import health_model


def check_health() -> dict:
    counts = health_model.get_database_health()
    return {
        "status": "ok",
        "database": "connected",
        "counts": counts,
        "versao": Config.APP_VERSION,
    }
