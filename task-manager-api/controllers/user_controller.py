import logging
from flask import current_app
from itsdangerous import URLSafeTimedSerializer
from sqlalchemy import func
from config.settings import MIN_PASSWORD_LENGTH, VALID_ROLES
from database import db
from middlewares.error_handler import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from models.task import Task
from models.user import User
from utils.helpers import validate_email

logger = logging.getLogger(__name__)


def _generate_auth_token(user: User) -> str:
    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
    return serializer.dumps({"user_id": user.id, "role": user.role}, salt="auth-token")


def list_users() -> list[dict]:
    rows = db.session.execute(
        db.select(User, func.count(Task.id).label("task_count"))
        .outerjoin(Task, Task.user_id == User.id)
        .group_by(User.id)
    ).all()

    result = []
    for user, task_count in rows:
        user_data = user.to_dict()
        user_data["task_count"] = task_count
        result.append(user_data)
    return result


def get_user(user_id: int) -> dict:
    user = db.session.get(User, user_id)
    if not user:
        raise NotFoundError("Usuário não encontrado")

    tasks = db.session.scalars(db.select(Task).where(Task.user_id == user_id)).all()
    data = user.to_dict()
    data["tasks"] = [t.to_dict() for t in tasks]
    return data


def create_user(data: dict | None) -> dict:
    if not data or not isinstance(data, dict):
        raise ValidationError("Dados inválidos")

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role", "user")

    if not name:
        raise ValidationError("Nome é obrigatório")
    if not email:
        raise ValidationError("Email é obrigatório")
    if not password:
        raise ValidationError("Senha é obrigatória")
    if not validate_email(email):
        raise ValidationError("Email inválido")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(f"Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres")
    if role not in VALID_ROLES:
        raise ValidationError("Role inválido")

    existing = db.session.scalar(db.select(User).where(User.email == email))
    if existing:
        raise ConflictError("Email já cadastrado")

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    logger.info("Usuário criado: %d - %s", user.id, user.name)
    return user.to_dict()


def update_user(user_id: int, data: dict | None) -> dict:
    user = db.session.get(User, user_id)
    if not user:
        raise NotFoundError("Usuário não encontrado")
    if not data or not isinstance(data, dict):
        raise ValidationError("Dados inválidos")

    if "name" in data:
        user.name = data["name"]

    if "email" in data:
        if not validate_email(data["email"]):
            raise ValidationError("Email inválido")
        existing = db.session.scalar(db.select(User).where(User.email == data["email"]))
        if existing and existing.id != user_id:
            raise ConflictError("Email já cadastrado")
        user.email = data["email"]

    if "password" in data:
        if len(data["password"]) < MIN_PASSWORD_LENGTH:
            raise ValidationError("Senha muito curta")
        user.set_password(data["password"])

    if "role" in data:
        if data["role"] not in VALID_ROLES:
            raise ValidationError("Role inválido")
        user.role = data["role"]

    if "active" in data:
        user.active = bool(data["active"])

    db.session.commit()
    return user.to_dict()


def delete_user(user_id: int) -> None:
    user = db.session.get(User, user_id)
    if not user:
        raise NotFoundError("Usuário não encontrado")

    db.session.execute(db.delete(Task).where(Task.user_id == user_id))
    db.session.delete(user)
    db.session.commit()
    logger.info("Usuário deletado: %d", user_id)


def get_user_tasks(user_id: int) -> list[dict]:
    user = db.session.get(User, user_id)
    if not user:
        raise NotFoundError("Usuário não encontrado")

    tasks = db.session.scalars(db.select(Task).where(Task.user_id == user_id)).all()
    return [t.to_dict(include_overdue=True) for t in tasks]


def login(data: dict | None) -> dict:
    if not data or not isinstance(data, dict):
        raise ValidationError("Dados inválidos")

    email = data.get("email")
    password = data.get("password")
    if not email or not password:
        raise ValidationError("Email e senha são obrigatórios")

    user = db.session.scalar(db.select(User).where(User.email == email))
    if not user or not user.check_password(password):
        raise UnauthorizedError("Credenciais inválidas")
    if not user.active:
        raise ForbiddenError("Usuário inativo")

    return {
        "message": "Login realizado com sucesso",
        "user": user.to_dict(),
        "token": _generate_auth_token(user),
    }
