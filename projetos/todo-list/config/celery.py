import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("config")

# Lê as configurações do Django que começam com CELERY_
app.config_from_object("django.conf:settings", namespace="CELERY")

# Celery descobre automaticamente arquivos tasks.py em cada app
app.autodiscover_tasks()
