# TODO List API com Django REST Framework

## Objetivo

Passo a passo para construir, containerizar, adicionar processamento assíncrono e comunicação em tempo real ao projeto `todo-list`.

---

## Parte 1 — API REST com Django REST Framework

### 1. Pré-requisitos

Antes de começar, garanta que você tem instalado:

- Python 3.10+
- pip (gerenciador de pacotes do Python)
- Git
- Docker e Docker Compose (para as Partes 2 e 3)

Verifique as versões:

```bash
python --version # >=3.10+
pip --version # >=25.2
git --version # >=2.43.0
docker --version # >= 29.1.2
docker compose version # >=v5.0.0
```

---

## 2. Instalação do projeto

### 2.1 Clone o repositório

```bash
git clone <url-do-repositório>
cd curso-django/todo-list
```

### 2.2 Crie e ative o ambiente virtual

```bash
# Criar o ambiente virtual
python -m venv .venv

# Ativar no Linux/macOS
source .venv/bin/activate

# Ativar no Windows
.venv\Scripts\activate
```

### 2.3 Instale as dependências

```bash
pip install -r requirements.txt
```

### 2.4 Configure as variáveis de ambiente

```bash
cp .env.example .env
```

Conteúdo do `.env` para desenvolvimento local (sem Docker):

```env
DEBUG=True
SECRET_KEY=sua-chave-secreta-aqui
ALLOWED_HOSTS=localhost,127.0.0.1
```

### 2.5 Execute as migrations e inicie o servidor

```bash
python manage.py migrate
python manage.py createsuperuser   # opcional
python manage.py runserver
```

A API estará disponível em: **http://127.0.0.1:8000/api/**

---

## 3. Estrutura do projeto

```
todo-list/
├── config/                     # Configuração global do projeto Django
│   ├── __init__.py             # Importa o app Celery (após Parte 2)
│   ├── asgi.py                 # Ponto de entrada ASGI — WebSockets (após Parte 3)
│   ├── celery.py               # Configuração do Celery (após Parte 2)
│   ├── settings.py             # Todas as configurações
│   ├── urls.py                 # Roteamento raiz HTTP
│   └── wsgi.py                 # Ponto de entrada WSGI
│
├── core/                       # App principal
│   ├── migrations/             # Histórico de alterações do banco de dados
│   ├── consumers.py            # Handlers WebSocket (após Parte 3)
│   ├── routing.py              # URLs WebSocket (após Parte 3)
│   ├── tasks.py                # Tarefas Celery (após Parte 2)
│   ├── models.py               # Modelos: Task, Tag, TaskTag
│   ├── serializers.py          # Serializers de leitura (GET)
│   ├── request_serializers.py  # Serializers de escrita (POST, PUT, PATCH)
│   ├── viewsets.py             # Lógica dos endpoints
│   ├── filters.py              # Filtros customizados
│   ├── urls.py                 # Roteamento HTTP da app
│   ├── admin.py                # Painel admin
│   └── tests.py                # Testes automatizados
│
├── .env                        # Variáveis de ambiente
├── Dockerfile                  # Imagem Docker (após Parte 2)
├── docker-compose.yml          # Orquestração (após Parte 2)
├── manage.py
└── requirements.txt
```

**Por que separar `serializers.py` de `request_serializers.py`?**

Serializers de **leitura** (GET) retornam dados enriquecidos com relacionamentos aninhados.
Serializers de **escrita** (POST/PUT/PATCH) recebem dados simples e executam a lógica de criação/atualização.
Separar os dois evita validações cruzadas e torna o código mais claro.

---

## 4. Configurações essenciais

**Arquivo:** `config/settings.py`

### 4.1 Apps instaladas

```python
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Django REST Framework
    "rest_framework",

    # Filtros avançados
    "django_filters",

    # App do projeto
    "core",
]
```

### 4.2 Configuração do Django REST Framework

```python
REST_FRAMEWORK = {
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 10,
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/hour",
        "user": "1000/hour",
    },
}
```

### 4.3 Variáveis de ambiente com python-decouple

```python
from decouple import config

SECRET_KEY = config("SECRET_KEY")
DEBUG = config("DEBUG", default=False, cast=bool)
ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="").split(",")
```

---

## 5. Models (modelos de dados)

**Arquivo:** `core/models.py`

### 5.1 BaseModel — modelo abstrato reutilizável

```python
import uuid
from django.db import models


class BaseModel(models.Model):
    """
    Modelo abstrato com campos de auditoria compartilhados.
    Nenhuma tabela é criada para este modelo.
    """

    # UUID como chave primária: mais seguro que IDs sequenciais
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Permite exclusão lógica sem remover do banco
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True
        indexes = [
            models.Index(fields=["created_at"]),
            models.Index(fields=["updated_at"]),
            models.Index(fields=["is_active"]),
        ]
```

### 5.2 Tag — categorias das tarefas

```python
class Tag(BaseModel):
    """Categorias reutilizáveis para organizar tarefas."""

    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
```

### 5.3 Task — a tarefa principal

```python
class Task(BaseModel):
    """Tarefa principal do sistema."""

    STATUS_CHOICES = [
        ("pending", "Pendente"),
        ("in_progress", "Em andamento"),
        ("completed", "Concluída"),
    ]

    PRIORITY_CHOICES = [
        (0, "Baixa"),
        (1, "Média"),
        (2, "Alta"),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    priority = models.IntegerField(choices=PRIORITY_CHOICES, default=0)
    tags = models.ManyToManyField("Tag", through="TaskTag", blank=True)
    due_date = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["priority", "-created_at"]),
        ]

    def __str__(self):
        return self.title
```

### 5.4 TaskTag — tabela intermediária Many-to-Many

```python
class TaskTag(BaseModel):
    """
    Tabela intermediária entre Task e Tag.
    Usar 'through' em vez do M2M automático permite adicionar campos extras.
    """

    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="task_tags")
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE, related_name="task_tags")

    class Meta:
        unique_together = [["task", "tag"]]
        indexes = [
            models.Index(fields=["task", "tag"]),
        ]

    def __str__(self):
        return f"{self.task.title} — {self.tag.name}"
```

### 5.5 Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

---

## 6. Serializers (serializadores)

### 6.1 Serializers de leitura — `core/serializers.py`

```python
from rest_framework import serializers
from core.models import Tag, Task, TaskTag


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name", "description", "is_active", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class TaskTagSerializer(serializers.ModelSerializer):
    tag_detail = TagSerializer(source="tag", read_only=True)

    class Meta:
        model = TaskTag
        fields = ["id", "tag", "tag_detail", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class TaskDetailSerializer(serializers.ModelSerializer):
    tags = TaskTagSerializer(source="task_tags", many=True, read_only=True)
    tag_list = serializers.PrimaryKeyRelatedField(
        source="tags", many=True, read_only=True
    )

    class Meta:
        model = Task
        fields = [
            "id", "title", "description", "status", "priority",
            "tags", "tag_list", "is_active", "created_at", "updated_at",
            "due_date", "completed_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "completed_at"]
```

### 6.2 Serializers de escrita — `core/request_serializers.py`

```python
from rest_framework import serializers
from core.models import Tag, Task, TaskTag


class TaskCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Aceita uma lista de IDs de tags e gerencia a associação automaticamente.
    """

    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        many=True,
        write_only=True,
        required=False,
    )

    class Meta:
        model = Task
        fields = [
            "id", "title", "description", "status", "priority",
            "tag_ids", "is_active", "due_date", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        tags = validated_data.pop("tag_ids", [])
        task = Task.objects.create(**validated_data)
        TaskTag.objects.bulk_create([
            TaskTag(task=task, tag=tag) for tag in tags
        ])
        return task

    def update(self, instance, validated_data):
        tags = validated_data.pop("tag_ids", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if tags is not None:
            instance.task_tags.all().delete()
            TaskTag.objects.bulk_create([
                TaskTag(task=instance, tag=tag) for tag in tags
            ])
        return instance
```

---

## 7. ViewSets (controladores da API)

**Arquivo:** `core/viewsets.py`

```python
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


class TagViewSet(viewsets.ModelViewSet):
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
    ViewSet completo para o recurso Task.
    Inclui ações customizadas além do CRUD padrão.
    """

    queryset = Task.objects.prefetch_related("tags").all()
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = TaskFilter
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "updated_at", "priority", "due_date"]
    ordering = ["-created_at"]

    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return TaskCreateUpdateSerializer
        return TaskDetailSerializer

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        """POST /api/tasks/{id}/complete/ — marca como concluída."""
        task = self.get_object()
        if task.status == "completed":
            return Response(
                {"detail": "Esta tarefa já está concluída."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        task.status = "completed"
        task.completed_at = timezone.now()
        task.save(update_fields=["status", "completed_at"])
        return Response(TaskDetailSerializer(task).data)

    @action(detail=False, methods=["get"])
    def pending(self, request):
        """GET /api/tasks/pending/ — lista tarefas pendentes."""
        queryset = self.get_queryset().filter(status="pending")
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(TaskDetailSerializer(page, many=True).data)
        return Response(TaskDetailSerializer(queryset, many=True).data)

    @action(detail=False, methods=["get"])
    def completed(self, request):
        """GET /api/tasks/completed/ — lista tarefas concluídas."""
        queryset = self.get_queryset().filter(status="completed")
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(TaskDetailSerializer(page, many=True).data)
        return Response(TaskDetailSerializer(queryset, many=True).data)
```

---

## 8. URLs e roteamento

### 8.1 URLs da app — `core/urls.py`

```python
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from core.viewsets import TagViewSet, TaskViewSet

router = DefaultRouter()
router.register(r"tags", TagViewSet)
router.register(r"tasks", TaskViewSet)

urlpatterns = [
    path("", include(router.urls)),
]
```

### 8.2 URLs raiz — `config/urls.py`

```python
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("core.urls")),
]
```

### 8.3 URLs geradas automaticamente pelo Router

| Método | URL                         | Ação             | Descrição                |
| ------ | --------------------------- | ---------------- | ------------------------ |
| GET    | `/api/tasks/`               | `list`           | Lista todas as tarefas   |
| POST   | `/api/tasks/`               | `create`         | Cria uma nova tarefa     |
| GET    | `/api/tasks/{id}/`          | `retrieve`       | Detalhes de uma tarefa   |
| PUT    | `/api/tasks/{id}/`          | `update`         | Atualiza completamente   |
| PATCH  | `/api/tasks/{id}/`          | `partial_update` | Atualização parcial      |
| DELETE | `/api/tasks/{id}/`          | `destroy`        | Remove uma tarefa        |
| POST   | `/api/tasks/{id}/complete/` | `complete`       | Marca como concluída     |
| GET    | `/api/tasks/pending/`       | `pending`        | Lista tarefas pendentes  |
| GET    | `/api/tasks/completed/`     | `completed`      | Lista tarefas concluídas |

---

## 9. Filtros, busca e ordenação

**Arquivo:** `core/filters.py`

```python
import django_filters
from core.models import Tag, Task


class TagFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(lookup_expr="icontains")

    class Meta:
        model = Tag
        fields = ["name"]


class TaskFilter(django_filters.FilterSet):
    """
    Exemplos de uso:
      GET /api/tasks/?status=pending
      GET /api/tasks/?priority__gte=1&priority__lte=2
      GET /api/tasks/?created_after=2025-01-01
    """

    title = django_filters.CharFilter(lookup_expr="icontains")
    status = django_filters.ChoiceFilter(choices=Task.STATUS_CHOICES)
    priority = django_filters.NumberFilter()
    priority__gte = django_filters.NumberFilter(field_name="priority", lookup_expr="gte")
    priority__lte = django_filters.NumberFilter(field_name="priority", lookup_expr="lte")
    tags = django_filters.ModelMultipleChoiceFilter(queryset=Tag.objects.all())
    created_after = django_filters.DateFilter(field_name="created_at", lookup_expr="gte")
    created_before = django_filters.DateFilter(field_name="created_at", lookup_expr="lte")

    class Meta:
        model = Task
        fields = ["title", "status", "priority", "tags", "created_after", "created_before"]
```

### Exemplos de uso

```bash
GET /api/tasks/?search=reunião
GET /api/tasks/?status=pending
GET /api/tasks/?priority=2
GET /api/tasks/?created_after=2025-01-01&created_before=2025-06-30
GET /api/tasks/?ordering=-priority
GET /api/tasks/?status=pending&priority=2&search=relatório&page=2
```

---

## 10. Admin Django

**Arquivo:** `core/admin.py`

```python
from django.contrib import admin
from core.models import Tag, Task, TaskTag


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ["name", "description", "created_at"]
    search_fields = ["name"]
    list_filter = ["created_at"]


class TaskTagInline(admin.TabularInline):
    model = TaskTag
    extra = 1


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ["title", "status", "priority", "due_date", "created_at"]
    list_filter = ["status", "priority", "created_at"]
    search_fields = ["title", "description"]
    inlines = [TaskTagInline]
```

---

## 11. Testando a API REST

### 11.1 Exemplos com curl

```bash
# Listar todas as tarefas
curl http://127.0.0.1:8000/api/tasks/

# Criar uma tag
curl -X POST http://127.0.0.1:8000/api/tags/ \
  -H "Content-Type: application/json" \
  -d '{"name": "trabalho", "description": "Tarefas de trabalho"}'

# Criar uma tarefa
curl -X POST http://127.0.0.1:8000/api/tasks/ \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Preparar relatório",
    "status": "pending",
    "priority": 2,
    "tag_ids": ["<uuid-da-tag>"]
  }'

# Marcar como concluída
curl -X POST http://127.0.0.1:8000/api/tasks/<uuid>/complete/
```

### 11.2 Testes automatizados — `core/tests.py`

```python
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from core.models import Task, Tag


class TagAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.tag = Tag.objects.create(name="trabalho")

    def test_list_tags(self):
        response = self.client.get("/api/tags/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("results", response.data)

    def test_create_tag(self):
        response = self.client.post(
            "/api/tags/",
            {"name": "pessoal", "description": "Tarefas pessoais"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Tag.objects.count(), 2)


class TaskAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.tag = Tag.objects.create(name="urgente")
        self.task = Task.objects.create(title="Tarefa de teste", status="pending")

    def test_create_task_with_tags(self):
        response = self.client.post(
            "/api/tasks/",
            {"title": "Nova tarefa", "status": "pending", "priority": 1,
             "tag_ids": [str(self.tag.id)]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_complete_task(self):
        response = self.client.post(f"/api/tasks/{self.task.id}/complete/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, "completed")
        self.assertIsNotNone(self.task.completed_at)

    def test_filter_pending_tasks(self):
        Task.objects.create(title="Concluída", status="completed")
        response = self.client.get("/api/tasks/?status=pending")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for task in response.data["results"]:
            self.assertEqual(task["status"], "pending")
```

### 11.3 Executando os testes

```bash
python manage.py test core
python manage.py test core --verbosity=2
```

---

## 12. Referência dos endpoints REST

### Tags

| Método | Endpoint          | Body (JSON)                             | Descrição           |
| ------ | ----------------- | --------------------------------------- | ------------------- |
| GET    | `/api/tags/`      | —                                       | Lista as tags       |
| POST   | `/api/tags/`      | `{"name": "...", "description": "..."}` | Cria uma tag        |
| GET    | `/api/tags/{id}/` | —                                       | Detalha uma tag     |
| PUT    | `/api/tags/{id}/` | `{"name": "...", "description": "..."}` | Atualiza uma tag    |
| PATCH  | `/api/tags/{id}/` | `{"name": "..."}`                       | Atualização parcial |
| DELETE | `/api/tags/{id}/` | —                                       | Remove uma tag      |

### Tasks

| Método | Endpoint                    | Body (JSON)                                                          | Descrição                |
| ------ | --------------------------- | -------------------------------------------------------------------- | ------------------------ |
| GET    | `/api/tasks/`               | —                                                                    | Lista as tarefas         |
| POST   | `/api/tasks/`               | `{"title": "...", "status": "...", "priority": N, "tag_ids": [...]}` | Cria uma tarefa          |
| GET    | `/api/tasks/{id}/`          | —                                                                    | Detalha uma tarefa       |
| PUT    | `/api/tasks/{id}/`          | (igual ao POST)                                                      | Atualiza completamente   |
| PATCH  | `/api/tasks/{id}/`          | (campos opcionais)                                                   | Atualização parcial      |
| DELETE | `/api/tasks/{id}/`          | —                                                                    | Remove uma tarefa        |
| POST   | `/api/tasks/{id}/complete/` | —                                                                    | Marca como concluída     |
| GET    | `/api/tasks/pending/`       | —                                                                    | Lista tarefas pendentes  |
| GET    | `/api/tasks/completed/`     | —                                                                    | Lista tarefas concluídas |

### Parâmetros de query para Tasks

| Parâmetro        | Tipo    | Exemplo                      | Descrição                        |
| ---------------- | ------- | ---------------------------- | -------------------------------- |
| `search`         | string  | `?search=relatório`          | Busca em título e descrição      |
| `status`         | string  | `?status=pending`            | Filtro por status                |
| `priority`       | integer | `?priority=2`                | Filtro por prioridade            |
| `priority__gte`  | integer | `?priority__gte=1`           | Prioridade maior ou igual a N    |
| `priority__lte`  | integer | `?priority__lte=2`           | Prioridade menor ou igual a N    |
| `tags`           | uuid    | `?tags=uuid1&tags=uuid2`     | Filtro por tags                  |
| `created_after`  | date    | `?created_after=2025-01-01`  | Criadas após a data              |
| `created_before` | date    | `?created_before=2025-12-31` | Criadas antes da data            |
| `ordering`       | string  | `?ordering=-priority`        | Ordenação (`-` para decrescente) |
| `page`           | integer | `?page=2`                    | Página (10 itens por página)     |

---

## 13. Documentação com drf-spectacular

### 13.1 Instalação

```bash
pip install drf-spectacular==0.28.0
```

### 13.2 Configuração em `settings.py`

```python
INSTALLED_APPS = [
    # ...
    "drf_spectacular",
]

REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # ... demais configurações
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Todo List API",
    "DESCRIPTION": "API REST para gerenciamento de tarefas e tags.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}
```

### 13.3 URLs em `config/urls.py`

```python
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("core.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/schema/swagger-ui/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/schema/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
```

### 13.4 Anotando ViewSets com `@extend_schema`

```python
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view


@extend_schema_view(
    list=extend_schema(summary="Listar tarefas", tags=["Tasks"], responses=TaskDetailSerializer),
    create=extend_schema(
        summary="Criar tarefa", tags=["Tasks"],
        request=TaskCreateUpdateSerializer,
        responses={201: TaskDetailSerializer},
    ),
    retrieve=extend_schema(summary="Detalhar tarefa", tags=["Tasks"], responses=TaskDetailSerializer),
    update=extend_schema(
        summary="Atualizar tarefa", tags=["Tasks"],
        request=TaskCreateUpdateSerializer,
        responses=TaskDetailSerializer,
    ),
    partial_update=extend_schema(
        summary="Atualizar parcialmente", tags=["Tasks"],
        request=TaskCreateUpdateSerializer,
        responses=TaskDetailSerializer,
    ),
    destroy=extend_schema(summary="Remover tarefa", tags=["Tasks"]),
)
class TaskViewSet(viewsets.ModelViewSet):
    # ...

    @extend_schema(
        summary="Marcar como concluída",
        tags=["Tasks"],
        request=None,
        responses={
            200: TaskDetailSerializer,
            400: OpenApiResponse(description="Tarefa já concluída"),
        },
    )
    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        # ...
```

| URL                                            | O que você vê              |
| ---------------------------------------------- | -------------------------- |
| `http://127.0.0.1:8000/api/schema/`            | Schema OpenAPI em YAML     |
| `http://127.0.0.1:8000/api/schema/swagger-ui/` | Swagger UI interativo      |
| `http://127.0.0.1:8000/api/schema/redoc/`      | ReDoc (leitura mais limpa) |

---

# Parte 2 — Tarefas Assíncronas com Celery e Docker

## 14. O que é Celery e para que serve

**Celery** é um sistema de filas de tarefas assíncronas. Ele permite executar operações demoradas fora do ciclo requisição/resposta HTTP.

| Sem Celery                         | Com Celery                        |
| ---------------------------------- | --------------------------------- |
| Enviar e-mail bloqueia a resposta  | E-mail enviado em background      |
| Gerar relatório pesado trava a API | Relatório processado por worker   |
| Processar upload de arquivo demora | Upload processado após a resposta |
| Atualizar status em lote é lento   | Lote executado periodicamente     |

### Componentes

```
┌─────────────┐   enfileira   ┌─────────┐   consome   ┌────────────┐
│   Django    │ ────────────► │  Redis  │ ◄────────── │   Celery   │
│  (Producer) │               │ (Broker)│             │  (Worker)  │
└─────────────┘               └─────────┘             └────────────┘
                                    │
                                    ▼
                               ┌─────────┐
                               │  Redis  │
                               │(Backend)│
                               └─────────┘
```

- **Producer**: Django que enfileira as tarefas
- **Broker**: Redis que armazena a fila
- **Worker**: processo Celery que executa as tarefas
- **Backend**: onde os resultados são armazenados

---

## 15. Arquitetura da solução com Docker

```
docker-compose
├── web       → Django + Daphne/ASGI (porta 8000)
├── worker    → Celery Worker
├── beat      → Celery Beat (tarefas periódicas)
├── flower    → Monitor de tarefas (porta 5555)
├── redis     → Broker + Backend + Channel Layer (porta 6379)
└── db        → PostgreSQL (porta 5432)
```

> **Por que PostgreSQL?** SQLite não suporta múltiplos processos simultâneos, o que o torna inadequado para uso em containers com workers.

---

## 16. Docker Compose

**Arquivo:** `docker-compose.yml`

```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: ${POSTGRES_DB:-todolist}
      POSTGRES_USER: ${POSTGRES_USER:-postgres}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-postgres}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-postgres}"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 5

  web:
    build: .
    # Daphne serve HTTP e WebSocket via ASGI
    command: daphne -b 0.0.0.0 -p 8000 config.asgi:application
    volumes:
      - .:/app
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy

  worker:
    build: .
    command: celery -A config worker --loglevel=info
    volumes:
      - .:/app
    env_file:
      - .env
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy

  beat:
    build: .
    command: >
      celery -A config beat --loglevel=info
      --scheduler django_celery_beat.schedulers:DatabaseScheduler
    volumes:
      - .:/app
    env_file:
      - .env
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy

  flower:
    build: .
    command: celery -A config flower --port=5555
    ports:
      - "5555:5555"
    env_file:
      - .env
    depends_on:
      - redis
      - worker

volumes:
  postgres_data:
```

---

## 17. Dockerfile

```dockerfile
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
```

---

## 18. Variáveis de ambiente

**Arquivo:** `.env`

```env
# Django
DEBUG=True
SECRET_KEY=sua-chave-secreta-aqui-troque-em-producao
ALLOWED_HOSTS=localhost,127.0.0.1,web

# Banco de dados
POSTGRES_DB=todolist
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
DB_HOST=db
DB_PORT=5432

# Celery / Redis
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

# Django Channels
CHANNEL_LAYERS_REDIS_URL=redis://redis:6379/1
```

> Adicione `.env` ao `.gitignore` para não expor credenciais.

---

## 19. Configurando o Celery no Django

### 19.1 Criar `config/celery.py`

```python
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("config")

# Lê as configurações do Django que começam com CELERY_
app.config_from_object("django.conf:settings", namespace="CELERY")

# Celery descobre automaticamente arquivos tasks.py em cada app
app.autodiscover_tasks()
```

### 19.2 Atualizar `config/__init__.py`

```python
# Garante que o app Celery seja carregado quando o Django iniciar
from .celery import app as celery_app

__all__ = ("celery_app",)
```

### 19.3 Adicionar ao `config/settings.py`

```python
# --- Banco de dados (PostgreSQL para Docker) ---
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("POSTGRES_DB", default="todolist"),
        "USER": config("POSTGRES_USER", default="postgres"),
        "PASSWORD": config("POSTGRES_PASSWORD", default="postgres"),
        "HOST": config("DB_HOST", default="db"),
        "PORT": config("DB_PORT", default="5432"),
    }
}

# --- Apps adicionais para Celery ---
INSTALLED_APPS = [
    # ... apps existentes ...
    "django_celery_results",   # salva resultados no banco
    "django_celery_beat",      # agenda tarefas periódicas
]

# --- Configurações do Celery ---
CELERY_BROKER_URL = config("CELERY_BROKER_URL", default="redis://localhost:6379/0")

# Salva resultados no banco via django-celery-results
CELERY_RESULT_BACKEND = "django-db"
CELERY_RESULT_EXTENDED = True
CELERY_RESULT_EXPIRES = 86400  # expira em 1 dia

CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE

# Cada worker pega uma tarefa por vez (evita acúmulo sem processamento)
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
```

---

## 20. Criando tasks (tarefas assíncronas)

**Arquivo:** `core/tasks.py`

```python
import logging

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def send_task_notification(self, task_id: str, message: str) -> dict:
    """
    Simula o envio de notificação sobre uma tarefa.
    Em produção: envio real de e-mail, SMS, push notification, etc.
    """
    try:
        from core.models import Task

        task = Task.objects.get(id=task_id)
        logger.info(f"Enviando notificação para '{task.title}': {message}")

        # Aqui entraria o código real:
        # send_mail(subject=..., message=..., from_email=..., recipient_list=[...])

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
```

---

## 21. Integrando tasks nas Views

Atualize `core/viewsets.py` para disparar tasks de forma assíncrona:

```python
from core.tasks import bulk_complete_tasks, send_task_notification


class TaskViewSet(viewsets.ModelViewSet):
    # ... configuração existente ...

    def perform_create(self, serializer):
        """Dispara notificação ao criar — .delay() retorna imediatamente."""
        task = serializer.save()
        send_task_notification.delay(
            task_id=str(task.id),
            message=f"Nova tarefa criada: {task.title}",
        )

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        task = self.get_object()
        if task.status == "completed":
            return Response({"detail": "Já concluída."}, status=400)
        task.status = "completed"
        task.completed_at = timezone.now()
        task.save(update_fields=["status", "completed_at"])

        # Notificação vai para a fila — não bloqueia a resposta HTTP
        send_task_notification.delay(
            task_id=str(task.id),
            message=f"Tarefa '{task.title}' foi concluída!",
        )
        return Response(TaskDetailSerializer(task).data)

    @action(detail=False, methods=["post"])
    def bulk_complete(self, request):
        """
        POST /api/tasks/bulk-complete/
        Body: { "task_ids": ["uuid1", "uuid2"] }
        Retorna 202 Accepted imediatamente.
        """
        task_ids = request.data.get("task_ids", [])
        if not task_ids:
            return Response({"error": "Informe ao menos um task_id."}, status=400)

        result = bulk_complete_tasks.delay(task_ids)
        return Response(
            {"message": "Processando em background.", "celery_task_id": result.id},
            status=status.HTTP_202_ACCEPTED,
        )
```

> **Nota:** `202 Accepted` é o código HTTP correto para indicar que a requisição foi recebida mas ainda não processada.

---

# Parte 3 — Comunicação em Tempo Real com WebSockets

## 22. O que são WebSockets e quando usar

**WebSocket** é um protocolo de comunicação bidirecional persistente entre cliente e servidor. Diferente do HTTP, onde o cliente sempre inicia as requisições, com WebSocket o servidor pode enviar mensagens ao cliente a qualquer momento.

| HTTP (REST)                           | WebSocket                           |
| ------------------------------------- | ----------------------------------- |
| Cliente pergunta, servidor responde   | Canal aberto nos dois sentidos      |
| Conexão encerrada após cada resposta  | Conexão persistente                 |
| Adequado para CRUD e consultas        | Adequado para eventos em tempo real |
| Polling necessário para dados ao vivo | Servidor envia quando há novidade   |

### Quando usar WebSocket

- Notificações em tempo real (tarefa concluída, nova tarefa criada)
- Status de progresso de tarefas longas
- Colaboração simultânea (múltiplos usuários editando)
- Dashboards ao vivo com contadores e métricas

---

## 23. Django Channels — conceitos fundamentais

**Django Channels** estende o Django para suportar WebSockets (e outros protocolos assíncronos) usando o padrão ASGI.

```
┌──────────────────────────────────────────────────────┐
│                    ASGI Application                   │
│                                                       │
│  ┌─────────────────────┐  ┌────────────────────────┐ │
│  │  HTTP (Django views) │  │  WebSocket (Channels)  │ │
│  └─────────────────────┘  └────────────────────────┘ │
└──────────────────────────────────────────────────────┘
         ▲                           ▲
         │                           │
   Requisições HTTP           Conexões WebSocket
```

### Terminologia

| Conceito          | O que é                                                           |
| ----------------- | ----------------------------------------------------------------- |
| **Consumer**      | Equivalente à view para WebSocket — processa conexões e mensagens |
| **Channel**       | Fila nomeada para uma conexão específica                          |
| **Group**         | Conjunto de canais — permite broadcast para múltiplos clientes    |
| **Channel Layer** | Backend de mensagens (Redis) que conecta consumers e grupos       |
| **ASGI**          | Interface assíncrona que substitui o WSGI para suportar WebSocket |

### Fluxo de uma mensagem WebSocket

```
Cliente (browser)
      │
      │  ws://localhost:8000/ws/tasks/
      ▼
  Daphne (ASGI server)
      │
      ▼
  ProtocolTypeRouter
      │  (identifica como WebSocket)
      ▼
  URLRouter (routing.py)
      │
      ▼
  TaskConsumer (consumers.py)
      │
      ▼
  Channel Layer (Redis)
      │
      ▼
  Broadcast para o grupo "tasks"
      │
      ▼
  Todos os clientes conectados no grupo
```

---

## 24. Configurando Django Channels

### 24.1 Instalar dependências

```bash
pip install channels==4.2.0 channels-redis==4.2.0 daphne==4.1.2
```

Adicione ao `requirements.txt`:

```txt
channels==4.2.0
channels-redis==4.2.0
daphne==4.1.2
```

### 24.2 Adicionar ao `settings.py`

```python
INSTALLED_APPS = [
    # Daphne deve ser o primeiro app para sobrescrever o runserver com suporte ASGI
    "daphne",

    "django.contrib.admin",
    # ... demais apps ...
    "channels",
    "core",
]

# Define o app ASGI (necessário para WebSocket)
ASGI_APPLICATION = "config.asgi.application"

# Channel Layer usa Redis como backend de mensagens
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [config("CHANNEL_LAYERS_REDIS_URL", default="redis://localhost:6379/1")],
        },
    },
}
```

> **Dica:** use um banco Redis diferente para o Channel Layer (`/1`) e para o Celery (`/0`) para evitar conflitos.

### 24.3 Atualizar `config/asgi.py`

O arquivo `asgi.py` define como a aplicação roteará conexões HTTP e WebSocket:

```python
import os

from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# Inicializa o Django antes de importar qualquer coisa que dependa de models
django_asgi_app = get_asgi_application()

# Importar o roteamento WebSocket após a inicialização do Django
from core.routing import websocket_urlpatterns  # noqa: E402

application = ProtocolTypeRouter({
    # Requisições HTTP normais passam pelo Django tradicional
    "http": django_asgi_app,

    # Conexões WebSocket passam pelo Channels
    "websocket": AllowedHostsOriginValidator(
        AuthMiddlewareStack(
            URLRouter(websocket_urlpatterns)
        )
    ),
})
```

- `ProtocolTypeRouter`: roteia por tipo de protocolo (HTTP ou WebSocket)
- `AllowedHostsOriginValidator`: rejeita conexões de origens não listadas em `ALLOWED_HOSTS`
- `AuthMiddlewareStack`: propaga o usuário autenticado do Django para o consumer

---

## 25. Consumers (handlers do WebSocket)

**Arquivo:** `core/consumers.py`

Um Consumer é a classe que processa eventos de uma conexão WebSocket — equivalente a uma view HTTP, mas para conexões persistentes.

```python
import json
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
        await self.accept()  # aceita a conexão

        logger.info(f"WebSocket conectado: {self.channel_name}")

        # Envia confirmação de conexão ao cliente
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
        Aqui você pode processar comandos vindos do browser.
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
        """
        Handler para o evento 'task.created'.
        Chamado quando uma nova tarefa é criada e o Django notifica o grupo.
        """
        await self.send_json({
            "type": "task_created",
            "task": event["task"],
        })

    async def task_updated(self, event):
        """
        Handler para o evento 'task.updated'.
        Chamado quando uma tarefa é atualizada (status, título, etc.).
        """
        await self.send_json({
            "type": "task_updated",
            "task": event["task"],
        })

    async def task_completed(self, event):
        """
        Handler para o evento 'task.completed'.
        Chamado quando uma tarefa é marcada como concluída.
        """
        await self.send_json({
            "type": "task_completed",
            "task": event["task"],
        })

    async def task_notification(self, event):
        """
        Handler genérico para notificações.
        Usado pelo worker Celery para enviar alertas ao frontend.
        """
        await self.send_json({
            "type": "notification",
            "message": event["message"],
            "task_id": event.get("task_id"),
        })
```

---

## 26. Roteamento WebSocket

**Arquivo:** `core/routing.py`

Define quais URLs aceitam conexões WebSocket e qual Consumer as processa:

```python
from django.urls import re_path

from core.consumers import TaskConsumer

websocket_urlpatterns = [
    # ws://localhost:8000/ws/tasks/
    # re_path permite usar regex — útil para capturar IDs na URL
    re_path(r"^ws/tasks/$", TaskConsumer.as_asgi()),
]
```

Para múltiplos consumers (ex: sala por ID de task):

```python
websocket_urlpatterns = [
    # Canal global de tarefas
    re_path(r"^ws/tasks/$", TaskConsumer.as_asgi()),

    # Canal específico por tarefa: ws://host/ws/tasks/uuid-da-task/
    re_path(r"^ws/tasks/(?P<task_id>[0-9a-f-]+)/$", TaskDetailConsumer.as_asgi()),
]
```

---

## 27. Transmitindo eventos do Django para o WebSocket

Para enviar mensagens a todos os clientes conectados, use `channel_layer.group_send()` em qualquer ponto do código Django — views, signals ou tasks Celery.

### 27.1 Via Django Signals

O jeito mais elegante: conecte o sinal `post_save` do model `Task` para transmitir automaticamente ao WebSocket sempre que uma tarefa for salva.

**Arquivo:** `core/signals.py`

```python
import json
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
        event_type = "task.created"
        handler = "task_created"
    elif instance.status == "completed":
        event_type = "task.completed"
        handler = "task_completed"
    else:
        event_type = "task.updated"
        handler = "task_updated"

    logger.info(f"Transmitindo evento '{event_type}' para o grupo '{TASKS_GROUP}'")

    # async_to_sync: permite chamar código assíncrono de contexto síncrono (signal)
    async_to_sync(channel_layer.group_send)(
        TASKS_GROUP,
        {
            "type": handler,   # corresponde ao método no Consumer
            "task": task_data,
        },
    )
```

**Registre os signals em `core/apps.py`:**

```python
from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"

    def ready(self):
        import core.signals  # noqa: F401 — registra os receivers
```

**Atualize `core/__init__.py`:**

```python
default_app_config = "core.apps.CoreConfig"
```

### 27.2 Via view/viewset (envio manual)

Você também pode enviar eventos diretamente de uma view quando necessário:

```python
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def notify_group(event_type: str, task_data: dict):
    """Utilitário para enviar mensagem ao grupo de tasks."""
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        "tasks",
        {"type": event_type, "task": task_data},
    )
```

---

## 28. Integrando Celery e WebSocket

Workers Celery rodam em processos separados. Para enviar uma notificação WebSocket de dentro de uma task Celery, use a mesma abordagem `async_to_sync`:

**Arquivo:** `core/tasks.py` — adicione a função de notificação:

```python
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def _notify_websocket(task_id: str, message: str):
    """Envia notificação ao grupo WebSocket a partir de uma task Celery."""
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return

    async_to_sync(channel_layer.group_send)(
        "tasks",
        {
            "type": "task_notification",   # handler no TaskConsumer
            "task_id": task_id,
            "message": message,
        },
    )


@shared_task(bind=True, max_retries=3)
def send_task_notification(self, task_id: str, message: str) -> dict:
    try:
        from core.models import Task

        task = Task.objects.get(id=task_id)
        logger.info(f"Processando notificação para '{task.title}'")

        # ... lógica real de envio de e-mail, SMS, etc. ...

        # Após processar, notifica o browser via WebSocket
        _notify_websocket(task_id, f"Notificação enviada: {message}")

        return {"status": "sent", "task_id": task_id, "task_title": task.title}

    except Exception as exc:
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
```

### Fluxo completo Celery + WebSocket

```
1. POST /api/tasks/{id}/complete/
         ↓
2. Django atualiza Task no banco
         ↓
3. Signal post_save dispara → envia evento "task_completed" ao grupo WebSocket
         ↓
4. Django chama send_task_notification.delay() → enfileira no Redis
         ↓
5. Django responde 200 OK ao cliente HTTP
         ↓
6. (Paralelo) Celery Worker processa a task de notificação
         ↓
7. Worker chama _notify_websocket() → envia evento "task_notification" ao grupo
         ↓
8. Todos os browsers conectados recebem ambos os eventos em tempo real
```

---

## 29. Cliente JavaScript (frontend)

Exemplo de como conectar ao WebSocket e reagir aos eventos:

```html
<!DOCTYPE html>
<html lang="pt-BR">
  <head>
    <meta charset="UTF-8" />
    <title>Todo List — Tempo Real</title>
  </head>
  <body>
    <h1>Tarefas em Tempo Real</h1>
    <div id="status">Conectando...</div>
    <ul id="notifications"></ul>

    <script>
      const statusEl = document.getElementById("status");
      const notifList = document.getElementById("notifications");

      // Conecta ao WebSocket
      const ws = new WebSocket("ws://localhost:8000/ws/tasks/");

      ws.onopen = () => {
        statusEl.textContent = "Conectado";
        statusEl.style.color = "green";
        console.log("WebSocket conectado");
      };

      ws.onclose = (event) => {
        statusEl.textContent = `Desconectado (código: ${event.code})`;
        statusEl.style.color = "red";

        // Reconexão automática após 3 segundos
        setTimeout(() => {
          window.location.reload();
        }, 3000);
      };

      ws.onerror = (error) => {
        console.error("Erro WebSocket:", error);
      };

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        console.log("Mensagem recebida:", data);

        const li = document.createElement("li");

        switch (data.type) {
          case "connection_established":
            li.textContent = `[Sistema] ${data.message}`;
            break;

          case "task_created":
            li.textContent = `[Nova] "${data.task.title}" foi criada`;
            li.style.color = "blue";
            break;

          case "task_updated":
            li.textContent = `[Atualizada] "${data.task.title}" → status: ${data.task.status}`;
            break;

          case "task_completed":
            li.textContent = `[Concluída] "${data.task.title}"`;
            li.style.color = "green";
            break;

          case "notification":
            li.textContent = `[Notificação] ${data.message}`;
            li.style.color = "orange";
            break;

          default:
            li.textContent = `[Evento] ${JSON.stringify(data)}`;
        }

        // Adiciona no topo da lista
        notifList.insertBefore(li, notifList.firstChild);
      };

      // Envia ping a cada 30s para manter a conexão viva
      setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "ping" }));
        }
      }, 30000);
    </script>
  </body>
</html>
```

---

## 30. Testando WebSockets

### 30.1 Via wscat (linha de comando)

```bash
# Instalar wscat
npm install -g wscat

# Conectar ao WebSocket
wscat -c ws://localhost:8000/ws/tasks/

# Após conectar, enviar mensagens:
> {"type": "ping"}
# Resposta esperada: {"type": "pong"}
```

### 30.2 Via Django Shell (simular envio)

```bash
docker compose exec web python manage.py shell
```

```python
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

channel_layer = get_channel_layer()

# Simula um evento de nova tarefa
async_to_sync(channel_layer.group_send)(
    "tasks",
    {
        "type": "task_created",
        "task": {
            "id": "00000000-0000-0000-0000-000000000001",
            "title": "Tarefa de teste via shell",
            "status": "pending",
            "priority": 1,
        },
    },
)
# Todos os clientes conectados em ws://localhost:8000/ws/tasks/
# devem receber este evento imediatamente
```

### 30.3 Testes automatizados com WebsocketCommunicator

```python
# core/tests.py
from channels.testing import WebsocketCommunicator
from django.test import TestCase

from config.asgi import application
from core.models import Task


class TaskConsumerTest(TestCase):

    async def test_connect_and_receive_confirmation(self):
        """Cliente conecta e recebe mensagem de confirmação."""
        communicator = WebsocketCommunicator(application, "/ws/tasks/")
        connected, _ = await communicator.connect()
        self.assertTrue(connected)

        # Recebe a mensagem de boas-vindas
        response = await communicator.receive_json_from()
        self.assertEqual(response["type"], "connection_established")

        await communicator.disconnect()

    async def test_ping_pong(self):
        """Cliente envia ping e recebe pong."""
        communicator = WebsocketCommunicator(application, "/ws/tasks/")
        await communicator.connect()
        await communicator.receive_json_from()  # descarta mensagem de conexão

        await communicator.send_json_to({"type": "ping"})
        response = await communicator.receive_json_from()
        self.assertEqual(response["type"], "pong")

        await communicator.disconnect()
```

> **Atenção:** `WebsocketCommunicator` usa `async/await` — os métodos de teste devem ser `async def`. O Django suporta testes assíncronos nativamente a partir da versão 4.1.

---

# Referências

## 31. Executando com Docker Compose

### Primeiro uso

```bash
cd todo-list

# Constrói as imagens
docker compose build

# Inicia todos os serviços em background
docker compose up -d

# Executa as migrações
docker compose exec web python manage.py migrate

# Cria o superusuário
docker compose exec web python manage.py createsuperuser

# Verifica os serviços
docker compose ps
```

### Saída esperada de `docker compose ps`

```
NAME                STATUS       PORTS
todo-list-web-1     Up           0.0.0.0:8000->8000/tcp
todo-list-worker-1  Up
todo-list-beat-1    Up
todo-list-flower-1  Up           0.0.0.0:5555->5555/tcp
todo-list-redis-1   Up           6379/tcp
todo-list-db-1      Up (healthy) 5432/tcp
```

### Verificar logs

```bash
docker compose logs -f worker    # tarefas Celery em execução
docker compose logs -f beat      # agendamentos periódicos
docker compose logs -f web       # requisições HTTP e WebSocket
docker compose logs -f           # todos os serviços
```

---

## 32. Monitoramento com Flower

O **Flower** é uma interface web para monitorar as tasks do Celery em tempo real.

Acesse: **http://localhost:5555**

### O que você pode ver

- **Dashboard**: workers ativos, tarefas processadas, falhas
- **Tasks**: histórico completo, status, tempo de execução
- **Workers**: estado de cada worker, fila, concorrência
- **Broker**: filas no Redis, tamanho de cada fila

---

## 33. Dependências completas

`requirements.txt` com todos os pacotes necessários:

```txt
# Django e DRF
Django==6.0.2
djangorestframework==3.16.1
django-filter==25.2
python-decouple==3.8
asgiref==3.11.1
sqlparse==0.5.3
tzdata==2025.1

# Documentação da API
drf-spectacular==0.28.0

# PostgreSQL
psycopg2-binary==2.9.10

# Celery (tarefas assíncronas)
celery==5.5.0
redis==5.2.1
django-celery-results==2.5.1
django-celery-beat==2.7.0

# Django Channels (WebSockets)
channels==4.2.0
channels-redis==4.2.0
daphne==4.1.2
```

---

## 34. Referência rápida de comandos

### Docker Compose

```bash
docker compose up -d                        # subir todos os serviços
docker compose down                         # parar e remover containers
docker compose build --no-cache             # reconstruir após mudar requirements.txt
docker compose restart worker               # reiniciar apenas o worker
docker compose logs -f worker beat          # logs do worker e beat
docker compose exec web python manage.py migrate  # rodar migrations
```

### Celery (dentro do container)

```bash
# Inspecionar workers ativos
docker compose exec worker celery -A config inspect active

# Ver tasks registradas
docker compose exec worker celery -A config inspect registered

# Pingar workers
docker compose exec worker celery -A config inspect ping

# Executar task manualmente
docker compose exec worker celery -A config call core.tasks.mark_overdue_tasks
```

### Django Channels

```bash
# Verificar se o channel layer está respondendo
docker compose exec web python manage.py shell -c "
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
cl = get_channel_layer()
print(async_to_sync(cl.group_send)('test', {'type': 'test'}) or 'OK')
"

# Testar conexão WebSocket via wscat
wscat -c ws://localhost:8000/ws/tasks/
```

---

> **Documentação oficial:**
>
> - Django REST Framework: https://www.django-rest-framework.org
> - Celery: https://docs.celeryq.dev/en/stable/django/first-steps-with-django.html
> - Django Channels: https://channels.readthedocs.io/en/stable/
