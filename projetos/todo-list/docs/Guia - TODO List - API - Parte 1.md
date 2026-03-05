# Guia Completo: Criar uma Todo List API com Django REST Framework do Zero

## 1. Configuração Inicial do Ambiente

### 1.1 Criar um diretório para o projeto

```bash
mkdir todo-list
cd todo-list
```

### 1.2 Criar e ativar um ambiente virtual

```bash
# Linux/Mac
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

## 2. Instalação de Dependências

```bash
pip install Django==6.0.2
pip install djangorestframework==3.16.1
pip install django-filter==25.2
pip install python-decouple==3.8
```

### Criar arquivo requirements.txt (opcional, para rastreio)

```bash
pip freeze > requirements.txt
```

- Quando o projeto é enviado para o git, as dependências não devem ser enviadas, com isso pecisamos guarda uma referência para configurações futuras do projeto

## 3. Criar o Projeto Django

```bash
django-admin startproject config .
```

- `django-admin`: Comando que permite o gerenciamento e criação de projetos Django
- `startproject`: Parâmetro que informa para ser criado um projeto django
- `config`: Nome do projeto
- `.`: Informa para criar o projeto na pasta atual e não criar uma pasta externa com o mesmo nome do projeto

**Resultado esperado:**

```
todo-list/
├── config/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── manage.py
└── requirements.txt
```

## 4. Criar o App "core"

```bash
python manage.py startapp core
```

- `core`: Por convenção, criamos o app core para organizar e centralizar todas as informações que serão compartilhadasb

**Resultado esperado:**

```
core/
├── migrations/
│   └── __init__.py
├── __init__.py
├── admin.py
├── apps.py
├── models.py
├── tests.py
├── views.py
└── urls.py (criar manualmente)
```

## 5. Configurar Django REST Framework e django-filter

### 5.0 Configurar Variáveis de Ambiente com python-decouple

Criar arquivo `.env` na raiz do projeto:

```env
# .env
DEBUG=True
SECRET_KEY=sua-chave-secreta-aqui-nao-use-em-producao
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=sqlite:///db.sqlite3
```

Criar arquivo `.env.example` para documentação (sem valores sensíveis):

```env
# .env.example
DEBUG=True
SECRET_KEY=seu-valor-aqui
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=sqlite:///db.sqlite3
```

### 5.1 Configurar python-decouple no `config/settings.py`

No **início** do arquivo settings.py, após os imports padrão:

```python
from pathlib import Path
from decouple import config

# Build paths
BASE_DIR = Path(__file__).resolve().parent.parent

# Carregar variáveis de ambiente
DEBUG = config('DEBUG', default=False, cast=bool)
SECRET_KEY = config('SECRET_KEY', default='insecure-key-change-me')
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1').split(',')
```

### 5.1.1 INSTALLED_APPS

```python
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'django_filters',
    'core',
]
```

### 5.2 Adicionar configurações do Django REST Framework ao final do settings.py:

```python
# Django REST Framework Configuration
REST_FRAMEWORK = {
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 10,
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle'
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour'
    }
}
```

## 6. Definir os Modelos

Abrir `core/models.py` e adicionar:

```python
from django.db import models
from django.utils import timezone
import uuid


class BaseModel(models.Model):
    """
    Modelo base abstrato com campos comuns
    Todos os modelos devem herdar deste para padronização
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True
        indexes = [
            models.Index(fields=['created_at']),
            models.Index(fields=['updated_at']),
            models.Index(fields=['is_active']),
        ]

    def __repr__(self):
        return f"<{self.__class__.__name__}: {self.id}>"


class Tag(BaseModel):
    """Modelo para tags/categorias de tarefas"""
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Tags'

    def __str__(self):
        return self.name


class Task(BaseModel):
    """Modelo para tarefas"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In progress'),
        ('completed', 'Completed'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    priority = models.IntegerField(default=0)  # 0 = baixa, 1 = média, 2 = alta
    tags = models.ManyToManyField(Tag, through='TaskTag', blank=True)
    due_date = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['priority', '-created_at']),
        ]

    def __str__(self):
        return self.title


class TaskTag(BaseModel):
    """Modelo de relacionamento Many-to-Many entre Task e Tag"""
    task = models.ForeignKey(Task, on_delete=models.CASCADE)
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('task', 'tag')
        verbose_name_plural = 'Task Tags'
        indexes = [
            models.Index(fields=['task', 'tag']),
        ]

    def __str__(self):
        return f"{self.task.title} - {self.tag.name}"
```

### 6.1 Entendendo o Modelo Base (BaseModel)

O `BaseModel` é uma classe abstrata que fornece campos comuns a todos os modelos:

| Campo        | Tipo          | Descrição                                                |
| ------------ | ------------- | -------------------------------------------------------- |
| `id`         | UUID          | Identificador único (mais seguro que inteiro sequencial) |
| `created_at` | DateTimeField | Data de criação (automático)                             |
| `updated_at` | DateTimeField | Data da última atualização (automático)                  |
| `is_active`  | BooleanField  | Flag para soft delete (desativação lógica)               |

**Vantagens:**

- ✅ Padronização em todos os modelos
- ✅ Índices de banco de dados otimizados
- ✅ UUID oferece melhor segurança que IDs sequenciais
- ✅ Soft delete com `is_active` (não deleta dados, apenas marca como inativo)
- ✅ Timestamps automáticos para auditoria
- ✅ DRY (Don't Repeat Yourself)

**Como usar herança:**

- Todos os modelos herdam de `BaseModel` em vez de `models.Model`
- Os campos `created_at`, `updated_at` e `is_active` já estão disponíveis
- Não precisam ser redefinidos em cada modelo

## 6.1 Proteger Arquivo .env com .gitignore

Criar ou atualizar `.gitignore` na raiz do projeto:

```gitignore
# Environment variables
.env
.env.local
.env.*.local

# Virtual Environment
venv/
env/
ENV/

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Django
*.log
local_settings.py
db.sqlite3
db.sqlite3-journal

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db
```

**⚠️ IMPORTANTE:** O arquivo `.env` **NÃO** deve ser commitado no Git. Apenas `.env.example` deve estar no repositório.

## 7. Criar Migrations e Aplicar ao Banco de Dados

```bash
# Gerar migrations
python manage.py makemigrations

# Aplicar migrations
python manage.py migrate
```

### 7.1 Nota Importante sobre UUID

O Django cria automaticamente um campo `id` inteiro se não especificarmos um `primary_key`. Como definimos `id` como UUID no `BaseModel`, o Django usará UUID em vez de inteiros sequenciais.

**Para testar:**

```bash
# Entrar no shell Django
python manage.py shell

# Criar uma tag para verificar o UUID gerado
from core.models import Tag
tag = Tag.objects.create(name="Importante")
print(tag.id)  # Mostrará algo como: 550e8400-e29b-41d4-a716-446655440000
```

**⚠️ Importante:**

- UUIDs são mais seguros e escaláveis
- Não revelam quantos registros existem
- Perfeitos para APIs públicas
- Um pouco mais lentos que inteiros (mas negligenciável)

## 8. Criar Serializers

### 8.1 Serializers Padrão

Criar arquivo `core/serializers.py` com serializers para **leitura** (GET):

```python
from rest_framework import serializers
from core.models import Task, Tag, TaskTag


class TagSerializer(serializers.ModelSerializer):
    """Serializer padrão para Tag (leitura/GET)"""
    class Meta:
        model = Tag
        fields = ['id', 'name', 'description', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class TaskTagSerializer(serializers.ModelSerializer):
    """Serializer padrão para TaskTag (leitura/GET)"""
    tag_detail = TagSerializer(source='tag', read_only=True)

    class Meta:
        model = TaskTag
        fields = ['id', 'tag', 'tag_detail', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class TaskDetailSerializer(serializers.ModelSerializer):
    """Serializer padrão para Task com tags aninhadas (leitura/GET)"""
    tags = TagSerializer(many=True, read_only=True)
    tag_list = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = ['id', 'title', 'description', 'status', 'priority',
                  'tags', 'tag_list', 'is_active', 'created_at', 'updated_at',
                  'due_date', 'completed_at']
        read_only_fields = ['id', 'created_at', 'updated_at', 'completed_at']

    def get_tag_list(self, obj):
        """Retorna IDs das tags"""
        return list(obj.tags.values_list('id', flat=True))
```

### 8.2 Serializers de Requisição

Criar arquivo `core/request_serializers.py` com serializers **customizados** para **escrita** (POST/PUT):

```python
from rest_framework import serializers
from core.models import Task, Tag


class TaskCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer customizado para criar/atualizar tarefas com tags múltiplas
    Usado apenas para POST, PUT e PATCH
    """
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        many=True,
        write_only=True,
        required=False
    )

    class Meta:
        model = Task
        fields = ['id', 'title', 'description', 'status', 'priority',
                  'tag_ids', 'is_active', 'due_date', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def create(self, validated_data):
        """Criar tarefa e adicionar tags"""
        tags = validated_data.pop('tag_ids', [])
        task = Task.objects.create(**validated_data)

        # Adicionar tags à tarefa
        for tag in tags:
            from core.models import TaskTag
            TaskTag.objects.create(task=task, tag=tag)

        return task

    def update(self, instance, validated_data):
        """Atualizar tarefa e tags"""
        tags = validated_data.pop('tag_ids', None)

        # Atualizar campos da tarefa
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Se tags foram fornecidas, atualizar
        if tags is not None:
            # Remover tags antigas
            instance.taskTag_set.all().delete()
            # Adicionar novas tags
            from core.models import TaskTag
            for tag in tags:
                TaskTag.objects.create(task=instance, tag=tag)

        return instance
```

### 8.3 Estrutura de Organização

```
core/
├── serializers.py           # Serializers padrão (GET)
├── request_serializers.py   # Serializers customizados (POST/PUT/PATCH)
├── models.py
├── views.py
└── ...
```

**Vantagens dessa separação:**

- ✅ **Separação de responsabilidades** - cada arquivo tem um propósito claro
- ✅ **Facilita manutenção** - lógica de escrita separada de leitura
- ✅ **Melhor legibilidade** - código mais organizado
- ✅ **Escalabilidade** - fácil adicionar novos serializers
- ✅ **Reutilização** - serializers padrão podem ser usados em múltiplos lugares

## 9. Criar Filters

Criar arquivo `core/filters.py`:

```python
from django_filters import rest_framework as filters
from core.models import Task, Tag


class TaskFilter(filters.FilterSet):
    """Filtros para o modelo Task"""
    title = filters.CharFilter(field_name='title', lookup_expr='icontains')
    status = filters.ChoiceFilter(
        choices=Task.STATUS_CHOICES,
        field_name='status'
    )
    priority = filters.NumberFilter(field_name='priority')
    priority_gte = filters.NumberFilter(field_name='priority', lookup_expr='gte')
    priority_lte = filters.NumberFilter(field_name='priority', lookup_expr='lte')
    tags = filters.ModelMultipleChoiceFilter(
        queryset=Tag.objects.all(),
        field_name='tags',
        to_field_name='id'
    )
    created_after = filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')

    class Meta:
        model = Task
        fields = ['title', 'status', 'priority', 'tags', 'created_after', 'created_before']


class TagFilter(filters.FilterSet):
    """Filtros para o modelo Tag"""
    name = filters.CharFilter(field_name='name', lookup_expr='icontains')

    class Meta:
        model = Tag
        fields = ['name']
```

## 10. Criar ViewSets

Crie o arquivio `core/viewsets.py` e adicionar:

```python
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.utils import timezone

from core.models import Task, Tag, TaskTag
# Importar serializers padrão
from core.serializers import TaskDetailSerializer, TagSerializer
# Importar serializers customizados para requisições
from core.request_serializers import TaskCreateUpdateSerializer
from core.filters import TaskFilter, TagFilter


class TagViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gerenciar Tags
    """
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = TagFilter
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'created_at']
    ordering = ['name']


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
    - GET /api/tasks/my-tasks/ - Listar tarefas do usuário
    - POST /api/tasks/{id}/complete/ - Marcar como concluída
    """
    queryset = Task.objects.all().prefetch_related('tags')
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = TaskFilter
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'updated_at', 'priority', 'due_date']
    ordering = ['-created_at']

    def get_serializer_class(self):
        """Usar serializer diferente para criar/atualizar"""
        if self.action in ['create', 'update', 'partial_update']:
            return TaskCreateUpdateSerializer
        return TaskDetailSerializer

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """
        Endpoint para marcar uma tarefa como concluída

        POST /api/tasks/{id}/complete/
        """
        task = self.get_object()
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save()

        serializer = self.get_serializer(task)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def pending(self, request):
        """
        Listar todas as tarefas pendentes

        GET /api/tasks/pending/
        """
        tasks = self.get_queryset().filter(status='pending')
        serializer = self.get_serializer(tasks, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def completed(self, request):
        """
        Listar todas as tarefas concluídas

        GET /api/tasks/completed/
        """
        tasks = self.get_queryset().filter(status='completed')
        serializer = self.get_serializer(tasks, many=True)
        return Response(serializer.data)
```

### 10.1 Estrutura de Importações

Note que agora importamos serializers de **dois arquivos diferentes**:

```python
# Serializers padrão (leitura/GET)
from core.serializers import TaskDetailSerializer, TagSerializer

# Serializers customizados (escrita/POST/PUT/PATCH)
from core.request_serializers import TaskCreateUpdateSerializer
```

O ViewSet usa `get_serializer_class()` para retornar o serializer apropriado baseado na ação (GET vs POST).

## 11. Configurar URLs

Criar arquivo `core/urls.py`:

```python
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from core.viewsets import TagViewSet, TaskViewSet

router = DefaultRouter()
router.register(r'tasks', TaskViewSet, basename='task')
router.register(r'tags', TagViewSet, basename='tag')

urlpatterns = [
    path('', include(router.urls)),
]
```

Atualizar `config/urls.py`:

```python
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('core.urls')),
]
```

## 12. Registrar Modelos no Admin (Opcional)

Abrir `core/admin.py` e adicionar:

```python
from django.contrib import admin
from core.models import Task, Tag, TaskTag


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ["name", "description", "created_at"]
    search_fields = ["name"]
    list_filter = ["created_at"]


class TaskTagInline(admin.TabularInline):
    """Inline para editar TaskTags dentro de Task"""

    model = TaskTag


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ["title", "status", "priority", "due_date", "created_at"]
    list_filter = ["status", "priority", "created_at"]
    search_fields = ["title", "description"]
    inlines = [TaskTagInline]

```

## 13. Testar a API

### 12.1 Configurar Variáveis de Ambiente

Após clonar o projeto:

```bash
# Copiar arquivo de exemplo
cp .env.example .env

# Editar .env com valores específicos do seu ambiente
# No Windows
copy .env.example .env
```

Depois, editar o arquivo `.env` e configurar:

```env
DEBUG=True          # True em desenvolvimento, False em produção
SECRET_KEY=gerar-uma-nova-chave-segura
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=sqlite:///db.sqlite3
```

**Para gerar uma SECRET_KEY segura:**

```bash
python manage.py shell
>>> from django.core.management.utils import get_random_secret_key
>>> get_random_secret_key()
```

### 13.1 Iniciar o servidor

```bash
python manage.py runserver
```

### 13.2 Criar um superusuário (opcional para admin)

```bash
python manage.py createsuperuser
```

### 13.3 Exemplos de requisições

#### Criar uma Tag

```bash
curl -X POST http://localhost:8000/api/tags/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Importante", "description": "Tarefas importantes"}'
```

#### Listar todas as Tags

```bash
curl http://localhost:8000/api/tags/
```

#### Criar uma Task com múltiplas Tags

```bash
curl -X POST http://localhost:8000/api/tasks/ \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Estudar Django",
    "description": "Aprender Django REST Framework",
    "status": "in_progress",
    "priority": 2,
    "tag_ids": ["550e8400-e29b-41d4-a716-446655440000", "550e8400-e29b-41d4-a716-446655440001"],
    "is_active": true,
    "due_date": "2024-12-31T23:59:59Z"
  }'
```

**Resposta esperada:**

```json
{
  "id": "650e8400-e29b-41d4-a716-446655440000",
  "title": "Estudar Django",
  "description": "Aprender Django REST Framework",
  "status": "in_progress",
  "priority": 2,
  "tags": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "Importante",
      "description": "Tarefas importantes",
      "is_active": true,
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:30:00Z"
    }
  ],
  "tag_list": [
    "550e8400-e29b-41d4-a716-446655440000",
    "550e8400-e29b-41d4-a716-446655440001"
  ],
  "is_active": true,
  "created_at": "2024-01-15T10:35:00Z",
  "updated_at": "2024-01-15T10:35:00Z",
  "due_date": "2024-12-31T23:59:59Z",
  "completed_at": null
}
```

#### Listar Tasks com Paginação

```bash
curl http://localhost:8000/api/tasks/?page=1
```

#### Filtrar Tasks por Status

```bash
curl http://localhost:8000/api/tasks/?status=pending
```

#### Filtrar Tasks por Tags

```bash
curl http://localhost:8000/api/tasks/?tags=1&tags=2
```

#### Filtrar Tasks por Prioridade

```bash
curl http://localhost:8000/api/tasks/?priority_gte=1
```

#### Buscar Tasks por Título

```bash
curl http://localhost:8000/api/tasks/?search=Django
```

#### Marcar Tarefa como Concluída

```bash
curl -X POST http://localhost:8000/api/tasks/650e8400-e29b-41d4-a716-446655440000/complete/ \
  -H "Content-Type: application/json"
```

#### Atualizar Tarefa com Novas Tags

```bash
curl -X PUT http://localhost:8000/api/tasks/650e8400-e29b-41d4-a716-446655440000/ \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Estudar Django Avançado",
    "description": "Aprender DRF avançado",
    "status": "in_progress",
    "priority": 2,
    "tag_ids": ["550e8400-e29b-41d4-a716-446655440000", "550e8400-e29b-41d4-a716-446655440002"]
  }'
```

## 14. Usar Postman ou Insomnia

1. Importar a URL base: `http://localhost:8000/api/`
2. Criar requisições para cada endpoint
3. Testar com diferentes parâmetros de filtro

## 15. Estrutura Final do Projeto

```
todo-list/
├── config/
│   ├── __init__.py
│   ├── settings.py              # Usa python-decouple para variáveis
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── core/
│   ├── migrations/
│   │   ├── __init__.py
│   │   └── 0001_initial.py
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── views.py
│   ├── serializers.py           # Serializers padrão (GET)
│   ├── request_serializers.py   # Serializers customizados (POST/PUT/PATCH)
│   ├── filters.py
│   ├── urls.py
│   └── tests.py
├── .env                         # ⚠️ NÃO COMMITAR (valores sensíveis)
├── .env.example                 # ✅ COMMITAR (modelo/documentação)
├── .gitignore                   # Protege arquivos sensíveis
├── manage.py
├── db.sqlite3
└── requirements.txt
```

### 15.1 Arquivo por Arquivo

| Arquivo                  | Responsabilidade                                           |
| ------------------------ | ---------------------------------------------------------- |
| `models.py`              | Definição dos modelos (Task, Tag, TaskTag) com BaseModel   |
| `serializers.py`         | Serializers padrão para **leitura** e resposta de API      |
| `request_serializers.py` | Serializers customizados para **escrita** (POST/PUT/PATCH) |
| `views.py`               | ViewSets que orquestram a lógica de negócio                |
| `filters.py`             | Filters customizados para buscas avançadas                 |
| `urls.py`                | Rotas da API                                               |
| `admin.py`               | Configuração do painel administrativo                      |

## 16. Dicas Importantes

### 16.0 Gerenciar Variáveis de Ambiente com python-decouple

**O que é python-decouple?**
Biblioteca que permite carregar variáveis de ambiente de um arquivo `.env` de forma segura.

**Funções úteis:**

```python
from decouple import config

# String
DATABASE_URL = config('DATABASE_URL')

# Com valor padrão
DEBUG = config('DEBUG', default=False)

# Com type casting
DEBUG = config('DEBUG', default=False, cast=bool)
PORT = config('PORT', default=8000, cast=int)

# Lista (split por vírgula)
ALLOWED_HOSTS = config('ALLOWED_HOSTS').split(',')
```

**Boas práticas:**

```env
# ✅ BOM: Valores sensíveis no .env
SECRET_KEY=abc123xyz
DATABASE_PASSWORD=senhaforte

# ❌ RUIM: Valores sensíveis no settings.py
SECRET_KEY = 'abc123xyz'
```

**Ordem de busca do config():**

1. Variáveis de ambiente do sistema
2. Arquivo `.env`
3. Valor padrão fornecido

**Comandos úteis:**

```bash
# Gerar SECRET_KEY
python manage.py shell
>>> from django.core.management.utils import get_random_secret_key
>>> get_random_secret_key()
```

### 16.0.1 Sobre o BaseModel

**Por que usar UUID em vez de ID inteiro?**

```python
# ❌ Ruim - ID sequencial revela informações
GET /api/tasks/1, /api/tasks/2, /api/tasks/3

# ✅ Bom - UUID é aleatório e seguro
GET /api/tasks/550e8400-e29b-41d4-a716-446655440000
```

**Implementar Soft Delete (usando is_active):**

```python
# Nos ViewSets, filtrar apenas registros ativos
class TaskViewSet(viewsets.ModelViewSet):
    def get_queryset(self):
        return Task.objects.filter(is_active=True)

# Para "deletar", apenas desativar
def perform_destroy(self, instance):
    instance.is_active = False
    instance.save()
```

**Adicionar novos campos ao BaseModel:**
Se precisar adicionar campos extras a todos os modelos:

```python
class BaseModel(models.Model):
    id = models.UUIDField(...)
    created_at = models.DateTimeField(...)
    updated_at = models.DateTimeField(...)
    is_active = models.BooleanField(...)
    deleted_at = models.DateTimeField(blank=True, null=True)  # Nova campo

    class Meta:
        abstract = True
```

### 16.1 Paginação

- A paginação é configurada por padrão com 10 itens por página
- Modificar em `settings.py` na chave `PAGE_SIZE`

### 16.2 Filters

- `django-filters` permite filtros complexos
- Combine com `SearchFilter` para busca textual
- Use `OrderingFilter` para ordenação

### 16.3 Serializers Dinâmicos

- `TaskCreateUpdateSerializer` para POST/PUT
- `TaskDetailSerializer` para GET
- Melhora a performance e clareza da API

### 16.4 Performance

- Use `prefetch_related()` para relações Many-to-Many
- Use `select_related()` para Foreign Keys
- Considere adicionar cache com `@cache_page(60 * 5)` em views

### 16.4.1 Queries Eficientes com BaseModel

**Usando os índices:**

```python
# ✅ Rápido - Usa índice criado no BaseModel
tasks = Task.objects.filter(status='pending', is_active=True).order_by('-created_at')

# ✅ Otimizado - Filtra por data
tasks = Task.objects.filter(created_at__gte='2024-01-01')
```

**Implementar filtros globais de is_active:**

```python
# Criar um Manager customizado
class ActiveManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_active=True)

# Usar no modelo
class Task(BaseModel):
    objects = models.Manager()  # Manager padrão
    active = ActiveManager()     # Manager que filtra apenas ativos

# Uso
active_tasks = Task.active.all()  # Apenas tarefas ativas
all_tasks = Task.objects.all()    # Todas as tarefas (inclusive inativas)
```

### 16.4.2 Separação de Serializers (serializers.py vs request_serializers.py)

**Por que separar?**

```
❌ Ruim: Tudo no mesmo arquivo
serializers.py
├── TagSerializer
├── TaskDetailSerializer
├── TaskTagSerializer
└── TaskCreateUpdateSerializer  # Lógica de escrita

✅ Bom: Separado por responsabilidade
serializers.py
├── TagSerializer
├── TaskDetailSerializer
└── TaskTagSerializer

request_serializers.py
└── TaskCreateUpdateSerializer  # Lógica de escrita isolada
```

**Padrão de uso no ViewSet:**

```python
def get_serializer_class(self):
    """Retorna serializer apropriado para cada ação"""
    if self.action in ['create', 'update', 'partial_update']:
        # Use request_serializer para POST/PUT/PATCH
        from core.request_serializers import TaskCreateUpdateSerializer
        return TaskCreateUpdateSerializer
    # Use serializer padrão para GET e outras ações
    from core.serializers import TaskDetailSerializer
    return TaskDetailSerializer
```

**Estrutura ideal:**

- `serializers.py`: Serializers de **leitura** e **resposta** (GET, detalhes)
- `request_serializers.py`: Serializers com **lógica de escrita** (POST, PUT, PATCH)

### 16.5 Validação Customizada

Para adicionar validações customizadas, use `validate_field_name()` nos serializers:

```python
def validate_title(self, value):
    if len(value) < 3:
        raise serializers.ValidationError("O título deve ter pelo menos 3 caracteres")
    return value
```

## 17. Próximos Passos

- [ ] Adicionar autenticação (Token ou JWT)
- [ ] Implementar permissões de usuário
- [ ] Adicionar testes unitários e de integração
- [ ] Configurar CORS
- [ ] Adicionar logs
- [ ] Documentação automática com Swagger/OpenAPI
- [ ] Deploy em produção

---

**Criado em:** 22/02/2026
**Versão:** 1.0
