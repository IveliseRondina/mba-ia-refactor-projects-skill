import logging
from flask import jsonify

logger = logging.getLogger(__name__)


class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class ValidationError(AppError):
    def __init__(self, message: str):
        super().__init__(message, status_code=400)


class UnauthorizedError(AppError):
    def __init__(self, message: str):
        super().__init__(message, status_code=401)


class NotFoundError(AppError):
    def __init__(self, message: str):
        super().__init__(message, status_code=404)


def register_error_handlers(app) -> None:
    @app.errorhandler(AppError)
    def handle_app_error(error: AppError):
        return jsonify({"erro": error.message, "sucesso": False}), error.status_code

    @app.errorhandler(404)
    def handle_not_found(_error):
        return jsonify({"erro": "Recurso não encontrado", "sucesso": False}), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(_error):
        return jsonify({"erro": "Método não permitido", "sucesso": False}), 405

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception):
        logger.exception("Erro inesperado na aplicação: %s", error)
        return jsonify({"erro": "Erro interno do servidor", "sucesso": False}), 500
