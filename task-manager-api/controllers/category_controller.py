from sqlalchemy import func
from config.settings import DEFAULT_COLOR
from database import db
from middlewares.error_handler import NotFoundError, ValidationError
from models.category import Category
from models.task import Task


def list_categories() -> list[dict]:
    rows = db.session.execute(
        db.select(Category, func.count(Task.id).label("task_count"))
        .outerjoin(Task, Task.category_id == Category.id)
        .group_by(Category.id)
    ).all()

    result = []
    for category, task_count in rows:
        cat_data = category.to_dict()
        cat_data["task_count"] = task_count
        result.append(cat_data)
    return result


def create_category(data: dict | None) -> dict:
    if not data or not isinstance(data, dict):
        raise ValidationError("Dados inválidos")

    name = data.get("name")
    if not name:
        raise ValidationError("Nome é obrigatório")

    category = Category(
        name=name,
        description=data.get("description", ""),
        color=data.get("color", DEFAULT_COLOR),
    )
    db.session.add(category)
    db.session.commit()
    return category.to_dict()


def update_category(cat_id: int, data: dict | None) -> dict:
    category = db.session.get(Category, cat_id)
    if not category:
        raise NotFoundError("Categoria não encontrada")
    if not data or not isinstance(data, dict):
        raise ValidationError("Dados inválidos")

    if "name" in data:
        category.name = data["name"]
    if "description" in data:
        category.description = data["description"]
    if "color" in data:
        category.color = data["color"]

    db.session.commit()
    return category.to_dict()


def delete_category(cat_id: int) -> None:
    category = db.session.get(Category, cat_id)
    if not category:
        raise NotFoundError("Categoria não encontrada")

    db.session.delete(category)
    db.session.commit()
