import logging
from sqlalchemy import func
from sqlalchemy.orm import joinedload
from config.settings import (
    DEFAULT_PRIORITY,
    MAX_PRIORITY,
    MAX_TITLE_LENGTH,
    MIN_PRIORITY,
    MIN_TITLE_LENGTH,
    VALID_STATUSES,
)
from database import db
from middlewares.error_handler import NotFoundError, ValidationError
from models.category import Category
from models.task import Task
from models.user import User
from utils.helpers import calculate_percentage, parse_date, utc_now

logger = logging.getLogger(__name__)


def _validate_and_extract_task_fields(data: dict | None, partial: bool = False) -> dict:
    if not data or not isinstance(data, dict):
        raise ValidationError("Dados inválidos")

    extracted: dict = {}

    if not partial or "title" in data:
        title = data.get("title")
        if not title:
            raise ValidationError("Título é obrigatório")
        if len(title) < MIN_TITLE_LENGTH:
            raise ValidationError("Título muito curto")
        if len(title) > MAX_TITLE_LENGTH:
            raise ValidationError("Título muito longo")
        extracted["title"] = title

    if "description" in data or not partial:
        extracted["description"] = data.get("description", "")

    if "status" in data or not partial:
        status = data.get("status", "pending")
        if status not in VALID_STATUSES:
            raise ValidationError("Status inválido")
        extracted["status"] = status

    if "priority" in data or not partial:
        priority = data.get("priority", DEFAULT_PRIORITY)
        if not isinstance(priority, int) or not (MIN_PRIORITY <= priority <= MAX_PRIORITY):
            raise ValidationError(f"Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}")
        extracted["priority"] = priority

    if "user_id" in data or not partial:
        user_id = data.get("user_id")
        if user_id is not None and not db.session.get(User, user_id):
            raise NotFoundError("Usuário não encontrado")
        extracted["user_id"] = user_id

    if "category_id" in data or not partial:
        category_id = data.get("category_id")
        if category_id is not None and not db.session.get(Category, category_id):
            raise NotFoundError("Categoria não encontrada")
        extracted["category_id"] = category_id

    if "due_date" in data:
        due_date_raw = data.get("due_date")
        if due_date_raw:
            parsed = parse_date(due_date_raw)
            if not parsed:
                raise ValidationError("Formato de data inválido. Use YYYY-MM-DD")
            extracted["due_date"] = parsed
        else:
            extracted["due_date"] = None

    if "tags" in data:
        tags = data.get("tags")
        if tags:
            extracted["tags"] = ",".join(tags) if isinstance(tags, list) else str(tags)
        else:
            extracted["tags"] = None

    return extracted


def list_tasks() -> list[dict]:
    tasks = db.session.scalars(
        db.select(Task).options(joinedload(Task.user), joinedload(Task.category))
    ).all()
    return [t.to_dict(include_overdue=True, include_relations=True) for t in tasks]


def get_task(task_id: int) -> dict:
    task = db.session.get(Task, task_id)
    if not task:
        raise NotFoundError("Task não encontrada")
    return task.to_dict(include_overdue=True)


def create_task(data: dict | None) -> dict:
    fields = _validate_and_extract_task_fields(data, partial=False)
    task = Task(**fields)
    db.session.add(task)
    db.session.commit()
    logger.info("Task criada: %d - %s", task.id, task.title)
    return task.to_dict()


def update_task(task_id: int, data: dict | None) -> dict:
    task = db.session.get(Task, task_id)
    if not task:
        raise NotFoundError("Task não encontrada")

    fields = _validate_and_extract_task_fields(data, partial=True)
    for key, value in fields.items():
        setattr(task, key, value)
    task.updated_at = utc_now()

    db.session.commit()
    logger.info("Task atualizada: %d", task.id)
    return task.to_dict()


def delete_task(task_id: int) -> None:
    task = db.session.get(Task, task_id)
    if not task:
        raise NotFoundError("Task não encontrada")

    db.session.delete(task)
    db.session.commit()
    logger.info("Task deletada: %d", task_id)


def search_tasks(query: str = "", status: str = "", priority_raw: str = "", user_id_raw: str = "") -> list[dict]:
    stmt = db.select(Task)

    if query:
        stmt = stmt.where(
            db.or_(
                Task.title.like(f"%{query}%"),
                Task.description.like(f"%{query}%"),
            )
        )
    if status:
        stmt = stmt.where(Task.status == status)
    if priority_raw:
        try:
            stmt = stmt.where(Task.priority == int(priority_raw))
        except ValueError as exc:
            raise ValidationError("Parâmetro priority deve ser um número inteiro") from exc
    if user_id_raw:
        try:
            stmt = stmt.where(Task.user_id == int(user_id_raw))
        except ValueError as exc:
            raise ValidationError("Parâmetro user_id deve ser um número inteiro") from exc

    tasks = db.session.scalars(stmt).all()
    return [t.to_dict() for t in tasks]


def get_task_stats() -> dict:
    status_rows = db.session.execute(
        db.select(Task.status, func.count(Task.id)).group_by(Task.status)
    ).all()
    counts = {status: count for status, count in status_rows}
    total = sum(counts.values())
    done = counts.get("done", 0)

    now = utc_now()
    overdue_count = db.session.scalar(
        db.select(func.count(Task.id)).where(
            Task.due_date.is_not(None),
            Task.due_date < now,
            Task.status.notin_(("done", "cancelled")),
        )
    ) or 0

    return {
        "total": total,
        "pending": counts.get("pending", 0),
        "in_progress": counts.get("in_progress", 0),
        "done": done,
        "cancelled": counts.get("cancelled", 0),
        "overdue": overdue_count,
        "completion_rate": calculate_percentage(done, total),
    }
