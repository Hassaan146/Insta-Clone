from django.urls import path

from .consumers import ChatConsumer

ws_patterns = [
    path('ws/chat/<int:group_id>', ChatConsumer.as_asgi()),
]
