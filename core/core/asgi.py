import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
# Django has to load before anything that imports models.
django_app = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402

from chat_message.auth import JWTAuthMiddleware  # noqa: E402
from chat_message.routing import ws_patterns  # noqa: E402

application = ProtocolTypeRouter({
    'http': django_app,
    'websocket': JWTAuthMiddleware(URLRouter(ws_patterns)),
})
