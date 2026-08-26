import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
import streamer.routing

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'watchparty.settings')

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(
        URLRouter(
            streamer.routing.websocket_urlpatterns
        )
    ),
})