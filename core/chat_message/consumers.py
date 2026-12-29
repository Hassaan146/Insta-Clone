from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from .models import Group
from .serializers import MessageSerializer

NOT_SIGNED_IN = 4401
NOT_A_MEMBER = 4403


def room_name(group_id):
    return f'group_{group_id}'


class ChatConsumer(AsyncJsonWebsocketConsumer):
    """One group's live chat. Send {"message": "..."}; everyone in the group receives it."""

    joined = False

    async def connect(self):
        self.user = self.scope['user']
        self.group_id = self.scope['url_route']['kwargs']['group_id']
        # Accept first: a browser only sees the reason for a refusal on an accepted connection.
        await self.accept(subprotocol='jwt' if 'jwt' in self.scope.get('subprotocols', []) else None)
        if not self.user.is_authenticated:
            return await self.close(code=NOT_SIGNED_IN)
        if not await self.is_member():
            return await self.close(code=NOT_A_MEMBER)
        await self.channel_layer.group_add(room_name(self.group_id), self.channel_name)
        self.joined = True

    async def disconnect(self, code):
        if self.joined:
            await self.channel_layer.group_discard(room_name(self.group_id), self.channel_name)

    async def receive(self, text_data=None, bytes_data=None, **kwargs):
        try:
            await super().receive(text_data=text_data, bytes_data=bytes_data, **kwargs)
        except ValueError:
            await self.send_json({'error': 'Send JSON like {"message": "Hello"}.'})

    async def receive_json(self, content, **kwargs):
        if not self.joined:
            return
        if not await self.is_member():
            return await self.close(code=NOT_A_MEMBER)
        text = content.get('message') if isinstance(content, dict) else None
        message, errors = await self.save_message(text)
        if errors:
            return await self.send_json({'error': errors})
        await self.channel_layer.group_send(
            room_name(self.group_id), {'type': 'chat.message', 'message': message}
        )

    async def chat_message(self, event):
        await self.send_json({'message': event['message']})

    async def member_removed(self, event):
        if event['user_id'] == self.user.id:
            await self.close(code=NOT_A_MEMBER)

    @database_sync_to_async
    def is_member(self):
        return Group.objects.filter(id=self.group_id, members=self.user).exists()

    @database_sync_to_async
    def save_message(self, text):
        serializer = MessageSerializer(data={'msg': text})
        if not serializer.is_valid():
            return None, serializer.errors['msg']
        # The sender is always the signed-in user, never a value from the client.
        serializer.save(sender=self.user, group_id=self.group_id)
        return dict(serializer.data), None
