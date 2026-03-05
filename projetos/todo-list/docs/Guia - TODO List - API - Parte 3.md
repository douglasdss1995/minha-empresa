# Guia Completo: Celery com Docker e Docker Compose — Todo List API

Passo a passo para configurar tarefas assíncronas com Celery, Redis e Docker no projeto `todo-list`.

---

## Sumário

1. [O que é Celery e para que serve](#1-o-que-é-celery-e-para-que-serve)
2. [Arquitetura da solução](#2-arquitetura-da-solução)
3. [Dependências](#3-dependências)
4. [Estrutura de arquivos](#4-estrutura-de-arquivos)
5. [Docker Compose](#5-docker-compose)
6. [Dockerfile](#6-dockerfile)
7. [Variáveis de ambiente](#7-variáveis-de-ambiente)
8. [Configurando o Celery no Django](#8-configurando-o-celery-no-django)
9. [Criando tarefas (tasks)](#9-criando-tarefas-tasks)
10. [Integrando tasks nas Views](#10-integrando-tasks-nas-views)
11. [Executando com Docker Compose](#11-executando-com-docker-compose)
12. [Monitoramento com Flower](#12-monitoramento-com-flower)
13. [Testando as tasks](#13-testando-as-tasks)
14. [Referência rápida de comandos](#14-referência-rápida-de-comandos)

---

## 1. O que é Celery e para que serve

**Celery** é um sistema de filas de tarefas assíncronas para Python. Ele permite executar operações demoradas fora do ciclo de requisição/resposta HTTP, evitando que o usuário precise esperar.

### Quando usar Celery

| Sem Celery (síncrono) | Com Celery (assíncrono) |
|---|---|
| Enviar e-mail bloqueia a resposta HTTP | E-mail enviado em background, resposta imediata |
| Gerar relatório pesado trava a API | Relatório gerado em worker separado |
| Processar upload de arquivo demora | Upload processado após resposta |
| Atualizar status em lote é lento | Lote executado por task periódica |

### Componentes principais

```
┌─────────────┐    enfileira     ┌─────────┐    consome     ┌────────────┐
│   Django    │ ───────────────► │  Redis  │ ◄────────────  │   Celery   │
│  (Producer) │                  │ (Broker)│                │  (Worker)  │
└─────────────┘                  └─────────┘                └────────────┘
                                      │
                                      ▼
                                 ┌─────────┐
                                 │  Redis  │
                                 │(Backend)│
                                 └─────────┘
```

- **Producer**: o Django que cria e enfileira as tarefas
- **Broker**: o Redis que armazena a fila de tarefas
- **Worker**: o processo Celery que consome e executa as tarefas
- **Backend**: onde os resultados das tarefas são armazenados (também Redis)

---

## 2. Arquitetura da solução

```
docker-compose
├── web          → Django (porta 8000)
├── worker       → Celery Worker
├── beat         → Celery Beat (tarefas periódicas)
├── flower       → Monitor de tarefas (porta 5555)
├── redis        → Broker + Backend (porta 6379)
└── db           → PostgreSQL (porta 5432)
```

> **Por que PostgreSQL?** Em produção com Docker, SQLite não é adequado pois não suporta múltiplos processos. Trocamos para PostgreSQL.

---

## 3. Dependências

Adicione ao `requirements.txt` do projeto `todo-list`:

```txt
# Existentes
asgiref==3.11.1
Django==6.0.2
django-filter==25.2
djangorestframework==3.16.1
python-decouple==3.8
sqlparse==0.5.3
tzdata==2025.1

# Celery
celery==5.5.0
redis==5.2.1
django-celery-results==2.5.1
django-celery-beat==2.7.0

# PostgreSQL
psycopg2-binary==2.9.10
```

---

## 4. Estrutura de arquivos

Após a configuração, o projeto terá esta estrutura:

```
todo-list/
├── config/
│   ├── __init__.py          ← importa app Celery
│   ├── celery.py            ← configuração do Celery (NOVO)
│   ├── settings.py          ← adicionar config Celery
│   ├── urls.py
│   └── wsgi.py
├── core/
│   ├── tasks.py             ← definição das tasks (NOVO)
│   ├── models.py
│   ├── viewsets.py
│   └── ...
├── .env                     ← variáveis de ambiente (NOVO)
├── Dockerfile               ← imagem Docker (NOVO)
├── docker-compose.yml       ← orquestração (NOVO)
└── requirements.txt
```

---

## 5. Docker Compose

Crie o arquivo `docker-compose.yml` na raiz do projeto `todo-list`:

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
    command: python manage.py runserver 0.0.0.0:8000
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
    command: celery -A config beat --loglevel=info --scheduler django_celery_beat.schedulers:DatabaseScheduler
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

## 6. Dockerfile

Crie o `Dockerfile` na raiz do projeto `todo-list`:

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

## 7. Variáveis de ambiente

Crie o arquivo `.env` na raiz do projeto `todo-list`:

```env
# Django
DEBUG=True
SECRET_KEY=sua-chave-secreta-aqui-troque-em-producao
ALLOWED_HOSTS=localhost,127.0.0.1,web

# Banco de dados
POSTGRES_DB=todolist
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
DATABASE_URL=postgresql://postgres:postgres@db:5432/todolist

# Celery / Redis
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
```

> **Importante:** adicione `.env` ao `.gitignore` para não expor credenciais.

---

## 8. Configurando o Celery no Django

### 8.1 Criar `config/celery.py`

```python
import os

from celery import Celery

# Define o módulo de settings do Django como padrão para o Celery
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("config")

# Lê as configurações do Django que começam com CELERY_
app.config_from_object("django.conf:settings", namespace="CELERY")

# Autodiscover tasks em todos os apps instalados
# Celery vai procurar por um arquivo tasks.py em cada app
app.autodiscover_tasks()
```

### 8.2 Atualizar `config/__init__.py`

```python
# Garante que o app Celery seja carregado quando o Django iniciar
from .celery import app as celery_app

__all__ = ("celery_app",)
```

### 8.3 Atualizar `config/settings.py`

Adicione as seguintes configurações ao final do arquivo:

```python
from decouple import config

# ... configurações existentes ...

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
    "django_celery_results",  # Salva resultados no banco
    "django_celery_beat",     # Agenda tarefas periódicas
]

# --- Configurações do Celery ---
CELERY_BROKER_URL = config("CELERY_BROKER_URL", default="redis://localhost:6379/0")
CELERY_RESULT_BACKEND = config("CELERY_RESULT_BACKEND", default="redis://localhost:6379/0")

# Serialização
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"

# Timezone
CELERY_TIMEZONE = TIME_ZONE

# Salva resultados no banco de dados (via django-celery-results)
CELERY_RESULT_BACKEND = "django-db"

# Guarda histórico de tarefas executadas
CELERY_RESULT_EXTENDED = True

# Expiração dos resultados (1 dia)
CELERY_RESULT_EXPIRES = 86400

# Número de tarefas que um worker pega por vez
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
```

> **Atenção:** quando usar `CELERY_RESULT_BACKEND = "django-db"`, o resultado é salvo na tabela `django_celery_results_taskresult`, o que facilita consultar via admin.

---

## 9. Criando tarefas (tasks)

Crie o arquivo `core/tasks.py`:

```python
import logging

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def send_task_notification(self, task_id: str, message: str) -> dict:
    """
    Simula o envio de notificação sobre uma tarefa.

    Em produção, aqui entraria o envio real de e-mail,
    SMS, push notification, etc.

    Args:
        task_id: UUID da tarefa
        message: mensagem a ser enviada

    Returns:
        dict com status e detalhes do envio
    """
    try:
        from core.models import Task

        task = Task.objects.get(id=task_id)

        # Simula processamento (ex: envio de e-mail)
        logger.info(f"Enviando notificação para tarefa '{task.title}': {message}")

        # Aqui entraria o código real de envio de e-mail:
        # send_mail(subject=..., message=..., ...)

        return {
            "status": "sent",
            "task_id": task_id,
            "task_title": task.title,
            "message": message,
            "sent_at": timezone.now().isoformat(),
        }

    except Exception as exc:
        logger.error(f"Erro ao enviar notificação para task {task_id}: {exc}")
        # Retry com backoff exponencial: 60s, 120s, 240s
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


@shared_task
def mark_overdue_tasks() -> dict:
    """
    Verifica e marca tarefas com prazo vencido.

    Esta task é projetada para ser executada periodicamente
    pelo Celery Beat (ex: a cada hora).

    Returns:
        dict com quantidade de tarefas atualizadas
    """
    from core.models import Task

    now = timezone.now()

    # Busca tarefas pendentes ou em progresso com prazo vencido
    overdue = Task.objects.filter(
        due_date__lt=now,
        status__in=["pending", "in_progress"],
        is_active=True,
    )

    count = overdue.count()

    if count:
        overdue.update(status="in_progress")  # ou outro status de "atrasado"
        logger.info(f"{count} tarefas marcadas como atrasadas.")

    return {"updated": count, "checked_at": now.isoformat()}


@shared_task
def bulk_complete_tasks(task_ids: list[str]) -> dict:
    """
    Marca múltiplas tarefas como concluídas em lote.

    Útil quando o usuário seleciona várias tarefas e clica em
    "Concluir todas". O processamento pesado fica no worker.

    Args:
        task_ids: lista de UUIDs das tarefas

    Returns:
        dict com quantidade de tarefas atualizadas
    """
    from core.models import Task

    now = timezone.now()
    updated = Task.objects.filter(
        id__in=task_ids,
        is_active=True,
    ).update(
        status="completed",
        completed_at=now,
    )

    logger.info(f"{updated} tarefas concluídas em lote.")

    return {
        "completed": updated,
        "total_requested": len(task_ids),
        "completed_at": now.isoformat(),
    }


@shared_task
def cleanup_completed_tasks(days: int = 30) -> dict:
    """
    Remove (desativa) tarefas concluídas mais antigas que N dias.

    Projetada para rodar periodicamente (ex: toda madrugada).

    Args:
        days: quantos dias atrás considerar como "antigo"

    Returns:
        dict com quantidade de tarefas desativadas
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

## 10. Integrando tasks nas Views

Atualize `core/viewsets.py` para disparar tasks de forma assíncrona:

```python
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.models import Tag, Task
from core.serializers import TagSerializer, TaskDetailSerializer
from core.request_serializers import TaskCreateUpdateSerializer
from core.filters import TagFilter, TaskFilter

# Importar as tasks
from core.tasks import bulk_complete_tasks, send_task_notification


class TaskViewSet(viewsets.ModelViewSet):
    # ... configuração existente ...

    def perform_create(self, serializer):
        """Dispara notificação assíncrona ao criar tarefa."""
        task = serializer.save()

        # .delay() enfileira a task — retorna imediatamente
        send_task_notification.delay(
            task_id=str(task.id),
            message=f"Nova tarefa criada: {task.title}",
        )

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        """Marca tarefa como concluída e notifica de forma assíncrona."""
        task = self.get_object()
        task.status = "completed"
        task.completed_at = timezone.now()
        task.save()

        # Notificação vai para a fila — não bloqueia a resposta
        send_task_notification.delay(
            task_id=str(task.id),
            message=f"Tarefa '{task.title}' foi concluída!",
        )

        serializer = self.get_serializer(task)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["post"])
    def bulk_complete(self, request):
        """
        Conclui múltiplas tarefas em background.

        POST /api/tasks/bulk-complete/
        Body: { "task_ids": ["uuid1", "uuid2", ...] }
        """
        task_ids = request.data.get("task_ids", [])

        if not task_ids:
            return Response(
                {"error": "Informe ao menos um task_id."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Enfileira o processamento em lote — responde imediatamente
        result = bulk_complete_tasks.delay(task_ids)

        return Response(
            {
                "message": "Processamento iniciado em background.",
                "celery_task_id": result.id,
            },
            status=status.HTTP_202_ACCEPTED,
        )
```

> **Dica:** o status HTTP `202 Accepted` é o código correto para indicar que a requisição foi aceita mas ainda não processada.

---

## 11. Executando com Docker Compose

### 11.1 Primeiro uso

```bash
# Entra no diretório do projeto
cd todo-list

# Constrói as imagens
docker compose build

# Inicia todos os serviços em background
docker compose up -d

# Executa as migrações (incluindo tabelas do Celery)
docker compose exec web python manage.py migrate

# Cria o superusuário
docker compose exec web python manage.py createsuperuser

# Verifica se tudo está rodando
docker compose ps
```

### 11.2 Saída esperada de `docker compose ps`

```
NAME                STATUS          PORTS
todo-list-web-1     Up              0.0.0.0:8000->8000/tcp
todo-list-worker-1  Up
todo-list-beat-1    Up
todo-list-flower-1  Up              0.0.0.0:5555->5555/tcp
todo-list-redis-1   Up              6379/tcp
todo-list-db-1      Up (healthy)    5432/tcp
```

### 11.3 Verificar logs

```bash
# Logs do worker (ver tarefas sendo executadas)
docker compose logs -f worker

# Logs do beat (ver agendamentos)
docker compose logs -f beat

# Logs da aplicação web
docker compose logs -f web

# Todos os logs juntos
docker compose logs -f
```

---

## 12. Monitoramento com Flower

O **Flower** é uma interface web para monitorar as tasks do Celery em tempo real.

Acesse: **http://localhost:5555**

### O que você pode ver no Flower

- **Dashboard**: workers ativos, tarefas processadas, falhas
- **Tasks**: histórico de todas as tarefas, status, tempo de execução
- **Workers**: estado de cada worker, fila, concorrência
- **Broker**: filas disponíveis no Redis, tamanho de cada fila

### Configurando autenticação no Flower (produção)

```yaml
# docker-compose.yml
flower:
  command: >
    celery -A config flower
    --port=5555
    --basic_auth=admin:senha_segura
```

---

## 13. Testando as tasks

### 13.1 Via Django Shell

```bash
docker compose exec web python manage.py shell
```

```python
# Dentro do shell Django
from core.tasks import send_task_notification, mark_overdue_tasks

# Executar task de forma SÍNCRONA (sem fila, direto no shell)
result = send_task_notification("uuid-de-uma-task", "Teste direto")
print(result)

# Executar task de forma ASSÍNCRONA (via Redis/Worker)
job = send_task_notification.delay("uuid-de-uma-task", "Teste via fila")
print(job.id)      # ID da task no Celery
print(job.status)  # PENDING, STARTED, SUCCESS, FAILURE
print(job.result)  # Resultado (disponível após conclusão)
```

### 13.2 Via chamada na API

```bash
# Criar uma tarefa (dispara send_task_notification.delay em background)
curl -X POST http://localhost:8000/api/tasks/ \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Estudar Celery",
    "description": "Aprender tarefas assíncronas",
    "status": "pending",
    "priority": 2
  }'

# Concluir em lote (retorna 202 Accepted imediatamente)
curl -X POST http://localhost:8000/api/tasks/bulk-complete/ \
  -H "Content-Type: application/json" \
  -d '{"task_ids": ["uuid1", "uuid2"]}'
```

### 13.3 Verificar resultado da task

```python
from celery.result import AsyncResult

# Checar status de uma task pelo ID
result = AsyncResult("id-retornado-pelo-delay")
print(result.status)   # 'SUCCESS'
print(result.result)   # {'status': 'sent', 'task_id': ...}
```

### 13.4 Testes unitários com mock

```python
# core/tests.py
from unittest.mock import patch

from django.test import TestCase

from core.models import Task
from core.tasks import bulk_complete_tasks, send_task_notification


class TaskCeleryTest(TestCase):

    def setUp(self):
        self.task = Task.objects.create(
            title="Tarefa de teste",
            status="pending",
        )

    def test_send_task_notification_executa_com_sucesso(self):
        """Task executa sem erro e retorna o status correto."""
        result = send_task_notification(str(self.task.id), "Teste")
        self.assertEqual(result["status"], "sent")
        self.assertEqual(result["task_id"], str(self.task.id))

    def test_bulk_complete_tasks_atualiza_status(self):
        """Task em lote atualiza status para completed."""
        result = bulk_complete_tasks([str(self.task.id)])
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, "completed")
        self.assertEqual(result["completed"], 1)

    @patch("core.tasks.send_task_notification.delay")
    def test_criar_task_dispara_notificacao(self, mock_delay):
        """Criar uma Task via API dispara a task de notificação."""
        self.client.post(
            "/api/tasks/",
            data={"title": "Nova tarefa", "status": "pending", "priority": 0},
            content_type="application/json",
        )
        mock_delay.assert_called_once()
```

> **Dica:** use `@patch("core.tasks.send_task_notification.delay")` nos testes para não depender do Redis em CI/CD.

---

## 14. Referência rápida de comandos

### Docker Compose

```bash
# Subir todos os serviços
docker compose up -d

# Parar todos os serviços
docker compose down

# Reconstruir imagem após mudar requirements.txt
docker compose build --no-cache

# Reiniciar apenas o worker
docker compose restart worker

# Ver logs em tempo real
docker compose logs -f worker beat
```

### Celery (dentro do container)

```bash
# Inspecionar workers ativos
docker compose exec worker celery -A config inspect active

# Ver filas registradas
docker compose exec worker celery -A config inspect registered

# Pingar workers
docker compose exec worker celery -A config inspect ping

# Executar task manualmente
docker compose exec worker celery -A config call core.tasks.mark_overdue_tasks
```

### Migrações

```bash
# Aplicar migrações (inclui tabelas do django-celery-results e django-celery-beat)
docker compose exec web python manage.py migrate

# Verificar migrações pendentes
docker compose exec web python manage.py showmigrations
```

---

## Resumo do fluxo

```
1. Cliente faz POST /api/tasks/
        ↓
2. Django cria a Task no banco de dados
        ↓
3. Django chama send_task_notification.delay(task_id, msg)
   → Retorna IMEDIATAMENTE com AsyncResult
        ↓
4. Django responde ao cliente com 201 Created
        ↓
5. (Em paralelo) Celery Worker pega a task do Redis
        ↓
6. Worker executa a função send_task_notification()
        ↓
7. Resultado salvo no Redis (ou banco via django-celery-results)
        ↓
8. Resultado visível no Flower (http://localhost:5555)
```

---

> Documentação oficial: https://docs.celeryq.dev/en/stable/django/first-steps-with-django.html
