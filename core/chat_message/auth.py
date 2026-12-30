"""Sign-in for WebSockets, using the same access token as the REST API.

Browsers cannot set headers on a WebSocket, so the token travels as a subprotocol:

    new WebSocket(url, ['jwt', accessToken])

Unlike a token in the address, this does not end up in access logs. Other clients may send the
usual `Authorization: Bearer <token>` header instead.
"""
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework.exceptions import APIException
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import TokenError


def read_token(scope):
    protocols = scope.get('subprotocols') or []
    if len(protocols) == 2 and protocols[0] == 'jwt':
        return protocols[1]
    header = dict(scope['headers']).get(b'authorization', b'').decode('latin-1')
    kind, _, token = header.partition(' ')
    return token if kind.lower() == 'bearer' else None


@database_sync_to_async
def get_user(token):
    authentication = JWTAuthentication()
    try:
        return authentication.get_user(authentication.get_validated_token(token))
    except (APIException, TokenError):
        return AnonymousUser()


class JWTAuthMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        token = read_token(scope)
        user = await get_user(token) if token else AnonymousUser()
        return await self.app({**scope, 'user': user}, receive, send)
