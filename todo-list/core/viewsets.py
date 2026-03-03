from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from core.filters import TagFilter, TaskFilter
from core.models import Tag, Task
from core.request_serializers import TaskCreateUpdateSerializer
from core.serializers import TagSerializer, TaskDetailSerializer
from core.tasks import bulk_complete_tasks, send_task_notification


class TagViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gerenciar Tags
    """

    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = TagFilter
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at"]
    ordering = ["name"]


class TaskViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gerenciar Tasks

    Endpoints disponíveis:
    - GET /api/tasks/ - Listar todas as tarefas
    - POST /api/tasks/ - Criar nova tarefa
    - GET /api/tasks/{id}/ - Detalhar tarefa
    - PUT /api/tasks/{id}/ - Atualizar tarefa completa
    - PATCH /api/tasks/{id}/ - Atualizar parcial
    - DELETE /api/tasks/{id}/ - Deletar tarefa
    - POST /api/tasks/{id}/complete/ - Marcar como concluída
    - GET /api/tasks/pending/ - Listar tarefas pendentes
    - GET /api/tasks/completed/ - Listar tarefas concluídas
    - POST /api/tasks/bulk-complete/ - Concluir múltiplas tarefas em lote
    """

    queryset = Task.objects.all().prefetch_related("tags")
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = TaskFilter
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "updated_at", "priority", "due_date"]
    ordering = ["-created_at"]

    def get_serializer_class(self):
        """Usar serializer diferente para criar/atualizar"""
        if self.action in ["create", "update", "partial_update"]:
            return TaskCreateUpdateSerializer
        return TaskDetailSerializer

    def perform_create(self, serializer):
        """Dispara notificação ao criar — .delay() retorna imediatamente."""
        task = serializer.save()
        send_task_notification.delay(
            task_id=str(task.id),
            message=f"Nova tarefa criada: {task.title}",
        )

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        """
        Endpoint para marcar uma tarefa como concluída

        POST /api/tasks/{id}/complete/
        """
        task = self.get_object()
        if task.status == "completed":
            return Response(
                {"detail": "Esta tarefa já está concluída."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        task.status = "completed"
        task.completed_at = timezone.now()
        task.save(update_fields=["status", "completed_at", "updated_at"])

        send_task_notification.delay(
            task_id=str(task.id),
            message=f"Tarefa '{task.title}' foi concluída!",
        )

        serializer = TaskDetailSerializer(task)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"])
    def pending(self, request):
        """
        Listar todas as tarefas pendentes

        GET /api/tasks/pending/
        """
        tasks = self.get_queryset().filter(status="pending")
        page = self.paginate_queryset(tasks)
        if page is not None:
            return self.get_paginated_response(TaskDetailSerializer(page, many=True).data)
        return Response(TaskDetailSerializer(tasks, many=True).data)

    @action(detail=False, methods=["get"])
    def completed(self, request):
        """
        Listar todas as tarefas concluídas

        GET /api/tasks/completed/
        """
        tasks = self.get_queryset().filter(status="completed")
        page = self.paginate_queryset(tasks)
        if page is not None:
            return self.get_paginated_response(TaskDetailSerializer(page, many=True).data)
        return Response(TaskDetailSerializer(tasks, many=True).data)

    @action(detail=False, methods=["post"])
    def bulk_complete(self, request):
        """
        POST /api/tasks/bulk-complete/
        Body: { "task_ids": ["uuid1", "uuid2"] }
        Retorna 202 Accepted imediatamente.
        """
        task_ids = request.data.get("task_ids", [])
        if not task_ids:
            return Response({"error": "Informe ao menos um task_id."}, status=status.HTTP_400_BAD_REQUEST)

        result = bulk_complete_tasks.delay(task_ids)
        return Response(
            {"message": "Processando em background.", "celery_task_id": result.id},
            status=status.HTTP_202_ACCEPTED,
        )
