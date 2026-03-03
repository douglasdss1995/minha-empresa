import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db.models.signals import post_save
from django.dispatch import receiver

from core.models import Task

logger = logging.getLogger(__name__)
channel_layer = get_channel_layer()

TASKS_GROUP = "tasks"


def _serialize_task(task: Task) -> dict:
    """Serializa os campos essenciais da task para envio via WebSocket."""
    return {
        "id": str(task.id),
        "title": task.title,
        "status": task.status,
        "priority": task.priority,
        "updated_at": task.updated_at.isoformat(),
        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
    }


@receiver(post_save, sender=Task)
def task_saved_handler(sender, instance: Task, created: bool, **kwargs):
    """
    Dispara automaticamente após salvar uma Task.
    Envia o evento WebSocket adequado de acordo com a operação.
    """
    if channel_layer is None:
        return

    task_data = _serialize_task(instance)

    if created:
        handler = "task_created"
    elif instance.status == "completed":
        handler = "task_completed"
    else:
        handler = "task_updated"

    logger.info(f"Transmitindo evento '{handler}' para o grupo '{TASKS_GROUP}'")

    # async_to_sync: permite chamar código assíncrono de contexto síncrono (signal)
    async_to_sync(channel_layer.group_send)(
        TASKS_GROUP,
        {
            "type": handler,
            "task": task_data,
        },
    )
