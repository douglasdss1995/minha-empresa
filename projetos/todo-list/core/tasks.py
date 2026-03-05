import logging

from asgiref.sync import async_to_sync
from celery import shared_task
from channels.layers import get_channel_layer
from django.utils import timezone

logger = logging.getLogger(__name__)


def _notify_websocket(task_id: str, message: str):
    """Envia notificação ao grupo WebSocket a partir de uma task Celery."""
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return

    async_to_sync(channel_layer.group_send)(
        "tasks",
        {
            "type": "task_notification",
            "task_id": task_id,
            "message": message,
        },
    )


@shared_task(bind=True, max_retries=3)
def send_task_notification(self, task_id: str, message: str) -> dict:
    """
    Simula o envio de notificação sobre uma tarefa.
    Em produção: envio real de e-mail, SMS, push notification, etc.
    """
    try:
        from core.models import Task

        task = Task.objects.get(id=task_id)
        logger.info(f"Processando notificação para '{task.title}'")

        # Após processar, notifica o browser via WebSocket
        _notify_websocket(task_id, f"Notificação enviada: {message}")

        return {
            "status": "sent",
            "task_id": task_id,
            "task_title": task.title,
            "message": message,
            "sent_at": timezone.now().isoformat(),
        }

    except Exception as exc:
        logger.error(f"Erro ao notificar task {task_id}: {exc}")
        # Retry com backoff: 60s, 120s, 240s
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


@shared_task
def mark_overdue_tasks() -> dict:
    """
    Marca como 'in_progress' todas as tarefas com prazo vencido.
    Projetada para rodar periodicamente via Celery Beat.
    """
    from core.models import Task

    now = timezone.now()
    overdue = Task.objects.filter(
        due_date__lt=now,
        status__in=["pending", "in_progress"],
        is_active=True,
    )
    count = overdue.count()
    if count:
        overdue.update(status="in_progress")
        logger.info(f"{count} tarefas marcadas como atrasadas.")

    return {"updated": count, "checked_at": now.isoformat()}


@shared_task
def bulk_complete_tasks(task_ids: list) -> dict:
    """
    Marca múltiplas tarefas como concluídas em lote.
    Útil para ações em massa disparadas pelo usuário.
    """
    from core.models import Task

    now = timezone.now()
    updated = Task.objects.filter(id__in=task_ids, is_active=True).update(
        status="completed",
        completed_at=now,
    )
    logger.info(f"{updated} tarefas concluídas em lote.")
    return {"completed": updated, "total_requested": len(task_ids)}


@shared_task
def cleanup_completed_tasks(days: int = 30) -> dict:
    """
    Desativa (soft delete) tarefas concluídas mais antigas que N dias.
    Projetada para rodar toda madrugada via Celery Beat.
    """
    from core.models import Task

    cutoff = timezone.now() - timezone.timedelta(days=days)
    updated = Task.objects.filter(
        status="completed",
        completed_at__lt=cutoff,
        is_active=True,
    ).update(is_active=False)

    logger.info(f"{updated} tarefas antigas desativadas.")
    return {"deactivated": updated, "older_than_days": days}
