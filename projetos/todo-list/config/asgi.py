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
