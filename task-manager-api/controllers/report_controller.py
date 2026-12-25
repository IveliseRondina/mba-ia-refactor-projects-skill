from datetime import timedelta
from sqlalchemy import case, func
from config.settings import HIGH_PRIORITY_THRESHOLD, RECENT_ACTIVITY_DAYS
from database import db
from middlewares.error_handler import NotFoundError
from models.category import Category
from models.task import Task
from models.user import User
from utils.helpers import calculate_percentage, utc_now


def get_summary_report() -> dict:
    now = utc_now()
    recent_cutoff = now - timedelta(days=RECENT_ACTIVITY_DAYS)

    total_users = db.session.scalar(db.select(func.count(User.id))) or 0
    total_categories = db.session.scalar(db.select(func.count(Category.id))) or 0

    status_counts = dict(
        db.session.execute(db.select(Task.status, func.count(Task.id)).group_by(Task.status)).all()
    )
    priority_counts = dict(
        db.session.execute(db.select(Task.priority, func.count(Task.id)).group_by(Task.priority)).all()
    )
    total_tasks = sum(status_counts.values())

    overdue_tasks = db.session.scalars(
        db.select(Task).where(
            Task.due_date.is_not(None),
            Task.due_date < now,
            Task.status.notin_(("done", "cancelled")),
        )
    ).all()

    overdue_list = [
        {
            "id": t.id,
            "title": t.title,
            "due_date": str(t.due_date),
            "days_overdue": (now - t.due_date).days,
        }
        for t in overdue_tasks
    ]

    recent_tasks = db.session.scalar(
        db.select(func.count(Task.id)).where(Task.created_at >= recent_cutoff)
    ) or 0
    recent_done = db.session.scalar(
        db.select(func.count(Task.id)).where(
            Task.status == "done",
            Task.updated_at >= recent_cutoff,
        )
    ) or 0

    productivity_rows = db.session.execute(
        db.select(
            User.id,
            User.name,
            func.count(Task.id).label("total_tasks"),
            func.coalesce(func.sum(case((Task.status == "done", 1), else_=0)), 0).label("completed_tasks"),
        )
        .outerjoin(Task, Task.user_id == User.id)
        .group_by(User.id)
    ).all()

    user_stats = [
        {
            "user_id": row.id,
            "user_name": row.name,
            "total_tasks": row.total_tasks,
            "completed_tasks": int(row.completed_tasks),
            "completion_rate": calculate_percentage(int(row.completed_tasks), row.total_tasks),
        }
        for row in productivity_rows
    ]

    return {
        "generated_at": str(now),
        "overview": {
            "total_tasks": total_tasks,
            "total_users": total_users,
            "total_categories": total_categories,
        },
        "tasks_by_status": {
            "pending": status_counts.get("pending", 0),
            "in_progress": status_counts.get("in_progress", 0),
            "done": status_counts.get("done", 0),
            "cancelled": status_counts.get("cancelled", 0),
        },
        "tasks_by_priority": {
            "critical": priority_counts.get(1, 0),
            "high": priority_counts.get(2, 0),
            "medium": priority_counts.get(3, 0),
            "low": priority_counts.get(4, 0),
            "minimal": priority_counts.get(5, 0),
        },
        "overdue": {
            "count": len(overdue_list),
            "tasks": overdue_list,
        },
        "recent_activity": {
            "tasks_created_last_7_days": recent_tasks,
            "tasks_completed_last_7_days": recent_done,
        },
        "user_productivity": user_stats,
    }


def get_user_report(user_id: int) -> dict:
    user = db.session.get(User, user_id)
    if not user:
        raise NotFoundError("Usuário não encontrado")

    tasks = db.session.scalars(db.select(Task).where(Task.user_id == user_id)).all()
    total = len(tasks)
    done = sum(1 for t in tasks if t.status == "done")
    pending = sum(1 for t in tasks if t.status == "pending")
    in_progress = sum(1 for t in tasks if t.status == "in_progress")
    cancelled = sum(1 for t in tasks if t.status == "cancelled")
    overdue = sum(1 for t in tasks if t.is_overdue())
    high_priority = sum(1 for t in tasks if t.priority <= HIGH_PRIORITY_THRESHOLD)

    return {
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
        },
        "statistics": {
            "total_tasks": total,
            "done": done,
            "pending": pending,
            "in_progress": in_progress,
            "cancelled": cancelled,
            "overdue": overdue,
            "high_priority": high_priority,
            "completion_rate": calculate_percentage(done, total),
        },
    }
