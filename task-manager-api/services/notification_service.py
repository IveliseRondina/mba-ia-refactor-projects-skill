import logging
import smtplib
from config.settings import Config
from utils.helpers import utc_now

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(
        self,
        email_host: str = Config.SMTP_HOST,
        email_port: int = Config.SMTP_PORT,
        email_user: str = Config.SMTP_USER,
        email_password: str = Config.SMTP_PASSWORD,
    ):
        self.notifications: list[dict] = []
        self.email_host = email_host
        self.email_port = email_port
        self.email_user = email_user
        self.email_password = email_password

    def send_email(self, to: str, subject: str, body: str) -> bool:
        if not self.email_user or not self.email_password:
            logger.warning("Credenciais SMTP não configuradas; envio ignorado para %s", to)
            return False
        try:
            with smtplib.SMTP(self.email_host, self.email_port) as server:
                server.starttls()
                server.login(self.email_user, self.email_password)
                message = f"Subject: {subject}\n\n{body}"
                server.sendmail(self.email_user, to, message)
            logger.info("Email enviado para %s", to)
            return True
        except Exception as exc:
            logger.error("Erro ao enviar email para %s: %s", to, exc)
            return False

    def notify_task_assigned(self, user, task) -> None:
        subject = f"Nova task atribuída: {task.title}"
        body = (
            f"Olá {user.name},\n\n"
            f"A task '{task.title}' foi atribuída a você.\n\n"
            f"Prioridade: {task.priority}\nStatus: {task.status}"
        )
        self.send_email(user.email, subject, body)
        self.notifications.append(
            {
                "type": "task_assigned",
                "user_id": user.id,
                "task_id": task.id,
                "timestamp": utc_now(),
            }
        )

    def notify_task_overdue(self, user, task) -> None:
        subject = f"Task atrasada: {task.title}"
        body = (
            f"Olá {user.name},\n\n"
            f"A task '{task.title}' está atrasada!\n\n"
            f"Data limite: {task.due_date}"
        )
        self.send_email(user.email, subject, body)

    def get_notifications(self, user_id: int) -> list[dict]:
        return [n for n in self.notifications if n["user_id"] == user_id]
