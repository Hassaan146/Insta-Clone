from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from django.db import IntegrityError, transaction
from django.test import TransactionTestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from core.asgi import application
from core.testing import ApiTestCase, make_user

from .models import Group, Message


class DirectMessageTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.message = self.as_ana.post('/messages/messages/user/ben/', {'msg': 'Hi Ben'}).data

    def test_both_people_see_the_conversation_and_nobody_else(self):
        self.assertEqual(self.as_ana.get('/messages/messages/user/ben/').data['count'], 1)
        self.assertEqual(self.as_ben.get('/messages/messages/user/ana/').data['results'][0]['msg'], 'Hi Ben')
        self.assertEqual(self.as_eve.get('/messages/messages/user/ben/').data['count'], 0)

    def test_sender_cannot_be_faked(self):
        response = self.as_eve.post('/messages/messages/user/ben/', {'msg': 'x', 'sender': 'ana'})
        self.assertEqual(response.data['sender'], 'eve')

    def test_only_the_sender_can_edit_or_delete(self):
        url = f"/messages/messages/{self.message['id']}/"
        for client in (self.as_ben, self.as_eve):
            self.assertEqual(client.patch(url, {'msg': 'x'}).status_code, 404)
            self.assertEqual(client.delete(url).status_code, 404)
        self.assertEqual(self.as_ana.patch(url, {'msg': 'Hello'}).data['msg'], 'Hello')
        self.assertEqual(self.as_ana.delete(url).status_code, 204)

    def test_database_refuses_a_message_with_no_destination(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Message.objects.create(sender=self.ana, msg='lost')


class GroupTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.group = self.as_ana.post('/messages/groups/', {'name': 'Trip', 'members': ['ben']}, format='json').data
        self.url = f"/messages/groups/{self.group['id']}/"

    def test_creator_is_admin_and_member(self):
        self.assertEqual(self.group['admin'], 'ana')
        self.assertEqual(set(self.group['members']), {'ana', 'ben'})

    def test_outsiders_cannot_read_a_group(self):
        for url in (self.url, self.url + 'messages/'):
            self.assertEqual(self.as_eve.get(url).status_code, 404)
            self.assertEqual(self.as_ben.get(url).status_code, 200)
        self.assertEqual(self.as_eve.get('/messages/groups/').data['count'], 0)

    def test_only_the_admin_can_change_a_group(self):
        self.assertEqual(self.as_ben.patch(self.url, {'members': ['ben']}, format='json').status_code, 403)
        self.assertEqual(self.as_ben.delete(self.url).status_code, 403)
        data = self.as_ana.patch(self.url, {'members': ['eve']}, format='json').data
        self.assertEqual(set(data['members']), {'ana', 'eve'})

    def test_when_the_admin_leaves_another_member_takes_over(self):
        self.assertEqual(self.as_ana.post(self.url + 'leave/').status_code, 204)
        self.assertEqual(self.as_ben.get(self.url).data['admin'], 'ben')


    def test_group_is_deleted_when_the_last_member_leaves(self):
        self.as_ana.post(self.url + 'leave/')
        self.assertEqual(self.as_eve.post(self.url + 'leave/').status_code, 404)
        self.as_ben.post(self.url + 'leave/')
        self.assertFalse(Group.objects.exists())


class LiveChatTests(TransactionTestCase):
    def setUp(self):
        self.ana, self.ben, self.eve = map(make_user, ('ana', 'ben', 'eve'))
        self.group = Group.objects.create(name='Trip', admin=self.ana)
        self.group.members.add(self.ana, self.ben)

    def socket(self, user, group_id=None):
        protocols = ['jwt', str(AccessToken.for_user(user))] if user else []
        return WebsocketCommunicator(application, f'/ws/chat/{group_id or self.group.id}', subprotocols=protocols)

    async def join(self, user):
        socket = self.socket(user)
        self.assertEqual(await socket.connect(), (True, 'jwt'))
        return socket

    async def test_message_reaches_the_group_and_is_saved(self):
        ana, ben = await self.join(self.ana), await self.join(self.ben)
        # A forged sender in the message is ignored.
        await ana.send_json_to({'message': 'Hello', 'sender_id': self.ben.id})
        for socket in (ana, ben):
            message = (await socket.receive_json_from())['message']
            self.assertEqual((message['msg'], message['sender']), ('Hello', 'ana'))
        self.assertEqual(await self.group.messages.acount(), 1)
        await ana.disconnect()
        await ben.disconnect()

    async def refused_code(self, socket):
        await socket.connect()
        return (await socket.receive_output())['code']

    async def test_strangers_are_refused(self):
        self.assertEqual(await self.refused_code(self.socket(None)), 4401)
        self.assertEqual(await self.refused_code(self.socket(self.eve)), 4403)
        self.assertEqual(await self.refused_code(self.socket(self.ana, group_id=999)), 4403)
        fake = WebsocketCommunicator(application, f'/ws/chat/{self.group.id}', subprotocols=['jwt', 'fake'])
        self.assertEqual(await self.refused_code(fake), 4401)

    async def test_authorization_header_works_too(self):
        header = f'Bearer {AccessToken.for_user(self.ana)}'.encode()
        socket = WebsocketCommunicator(application, f'/ws/chat/{self.group.id}', headers=[(b'authorization', header)])
        await socket.connect()
        await socket.send_json_to({'message': 'Hi'})
        self.assertEqual((await socket.receive_json_from())['message']['sender'], 'ana')
        await socket.disconnect()

    async def test_bad_messages_get_an_error_and_keep_the_connection(self):
        ana = await self.join(self.ana)
        await ana.send_to(text_data='not json')
        self.assertIn('error', await ana.receive_json_from())
        for text in ('', None, 'x' * 2001):
            await ana.send_json_to({'message': text})
            self.assertIn('error', await ana.receive_json_from())
        await ana.send_json_to(['a', 'list'])
        self.assertIn('error', await ana.receive_json_from())
        self.assertEqual(await Message.objects.acount(), 0)
        await ana.disconnect()

    async def test_removed_member_is_disconnected(self):
        ben = await self.join(self.ben)

        def remove_ben():
            client = APIClient()
            client.force_authenticate(self.ana)
            client.patch(f'/messages/groups/{self.group.id}/', {'members': []}, format='json')

        await sync_to_async(remove_ben)()
        self.assertEqual((await ben.receive_output())['code'], 4403)

    async def test_removal_without_an_event_still_stops_the_chat(self):
        ana, ben = await self.join(self.ana), await self.join(self.ben)
        await self.group.members.aremove(self.ben)
        await ben.send_json_to({'message': 'Still here?'})
        self.assertEqual((await ben.receive_output())['code'], 4403)
        self.assertEqual(await Message.objects.acount(), 0)
        await ana.disconnect()

    async def test_removed_member_receives_nothing(self):
        ana, ben = await self.join(self.ana), await self.join(self.ben)
        await self.group.members.aremove(self.ben)
        await ana.send_json_to({'message': 'Secret'})
        self.assertEqual((await ben.receive_output())['code'], 4403)
        await ana.disconnect()

    async def test_deleting_the_group_closes_the_chat(self):
        ben = await self.join(self.ben)

        def delete_group():
            client = APIClient()
            client.force_authenticate(self.ana)
            return client.delete(f'/messages/groups/{self.group.id}/').status_code

        self.assertEqual(await sync_to_async(delete_group)(), 204)
        self.assertEqual((await ben.receive_output())['code'], 4403)

    async def test_sending_too_fast_is_refused(self):
        ana = await self.join(self.ana)
        for _ in range(11):
            await ana.send_json_to({'message': 'Hi'})
        replies = [await ana.receive_json_from() for _ in range(11)]
        self.assertEqual(sum('error' in r for r in replies), 1)
        self.assertEqual(await Message.objects.acount(), 10)
        await ana.disconnect()
