from flask import Blueprint, jsonify
from config.settings import Config
from controllers import health_controller

system_bp = Blueprint("system", __name__)


@system_bp.route("/", methods=["GET"])
def index():
    return jsonify(
        {
            "mensagem": "Bem-vindo à API da Loja",
            "versao": Config.APP_VERSION,
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        }
    ), 200


@system_bp.route("/health", methods=["GET"])
def health_check():
    status = health_controller.check_health()
    return jsonify(status), 200
