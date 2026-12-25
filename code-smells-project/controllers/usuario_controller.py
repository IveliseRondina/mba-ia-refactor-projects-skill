import logging
import sqlite3
from werkzeug.security import check_password_hash, generate_password_hash
from middlewares.error_handler import NotFoundError, UnauthorizedError, ValidationError
from models import usuario_model

logger = logging.getLogger(__name__)


def listar_usuarios() -> list[dict]:
    return usuario_model.list_all()


def buscar_usuario(usuario_id: int) -> dict:
    usuario = usuario_model.get_by_id(usuario_id)
    if not usuario:
        raise NotFoundError("Usuário não encontrado")
    return usuario


def criar_usuario(dados: dict | None) -> int:
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")

    nome = str(dados.get("nome", "")).strip()
    email = str(dados.get("email", "")).strip()
    senha = str(dados.get("senha", ""))

    if not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")

    senha_hash = generate_password_hash(senha)
    try:
        usuario_id = usuario_model.create(nome=nome, email=email, senha_hash=senha_hash)
    except sqlite3.IntegrityError as exc:
        raise ValidationError("Email já cadastrado") from exc

    logger.info("Usuário criado: %s", email)
    return usuario_id


def login(dados: dict | None) -> dict:
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")

    email = str(dados.get("email", "")).strip()
    senha = str(dados.get("senha", ""))

    if not email or not senha:
        raise ValidationError("Email e senha são obrigatórios")

    usuario = usuario_model.get_auth_by_email(email)
    if not usuario or not check_password_hash(usuario["senha"], senha):
        logger.warning("Tentativa de login falhou para: %s", email)
        raise UnauthorizedError("Email ou senha inválidos")

    logger.info("Login bem-sucedido: %s", email)
    return {
        "id": usuario["id"],
        "nome": usuario["nome"],
        "email": usuario["email"],
        "tipo": usuario["tipo"],
    }
