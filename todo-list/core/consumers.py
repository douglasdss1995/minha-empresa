import logging

from channels.generic.websocket import AsyncJsonWebsocketConsumer

logger = logging.getLogger(__name__)

# Nome do grupo de broadcast — todos os clientes conectados recebem as mensagens
TASKS_GROUP = "tasks"


class TaskConsumer(AsyncJsonWebsocketConsumer):
    """
    Consumer para atualizações em tempo real das tarefas.

    Cada cliente que abre ws://host/ws/tasks/ recebe uma instância
    deste consumer. Ao se conectar, entra no grupo "tasks".
    Qualquer mensagem enviada ao grupo chega a todos os clientes.
    """

    async def connect(self):
        """
        Chamado quando o cliente abre a conexão WebSocket.
        Adiciona o canal deste cliente ao grupo "tasks".
        """
        await self.channel_layer.group_add(TASKS_GROUP, self.channel_name)
        await self.accept()

        logger.info(f"WebSocket conectado: {self.channel_name}")

        await self.send_json({
            "type": "connection_established",
            "message": "Conectado ao canal de tarefas.",
        })

    async def disconnect(self, close_code):
        """
        Chamado quando o cliente fecha a conexão.
        Remove o canal do grupo.
        """
        await self.channel_layer.group_discard(TASKS_GROUP, self.channel_name)
        logger.info(f"WebSocket desconectado: {self.channel_name} (código: {close_code})")

    async def receive_json(self, content):
        """
        Chamado quando o cliente envia uma mensagem ao servidor.
        """
        message_type = content.get("type")
        logger.info(f"Mensagem recebida: {content}")

        if message_type == "ping":
            await self.send_json({"type": "pong"})

    # -------------------------------------------------------------------------
    # Handlers de eventos do grupo
    # Os métodos abaixo são chamados quando uma mensagem é enviada ao grupo
    # via channel_layer.group_send(). O nome do método corresponde ao campo
    # "type" da mensagem, com "." substituído por "_".
    # -------------------------------------------------------------------------

    async def task_created(self, event):
        """Handler para o evento 'task.created'."""
        await self.send_json({
            "type": "task_created",
            "task": event["task"],
        })

    async def task_updated(self, event):
        """Handler para o evento 'task.updated'."""
        await self.send_json({
            "type": "task_updated",
            "task": event["task"],
        })

    async def task_completed(self, event):
        """Handler para o evento 'task.completed'."""
        await self.send_json({
            "type": "task_completed",
            "task": event["task"],
        })

    async def task_notification(self, event):
        """Handler genérico para notificações do worker Celery."""
        await self.send_json({
            "type": "notification",
            "message": event["message"],
            "task_id": event.get("task_id"),
        })
