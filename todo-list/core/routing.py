from django.urls import re_path

from core.consumers import TaskConsumer

websocket_urlpatterns = [
    # ws://localhost:8000/ws/tasks/
    re_path(r"^ws/tasks/$", TaskConsumer.as_asgi()),
]
