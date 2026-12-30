from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

OLD = [('account', '0002_alter_profile_bio_alter_profile_dp'), ('post', '0001_initial'), ('chat_message', '0001_initial')]


class UpgradeTests(TransactionTestCase):
    """Data from the first version of the app survives the upgrade."""

    def migrate(self, targets):
        executor = MigrationExecutor(connection)
        executor.migrate(targets)
        return MigrationExecutor(connection).loader.project_state(targets).apps

    def setUp(self):
        self.latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
        self.addCleanup(lambda: self.migrate(self.latest))
        self.old = self.migrate(OLD)

    def test_follows_group_messages_and_comments_are_kept(self):
        User = self.old.get_model('auth', 'User')
        ana, ben = (User.objects.create(username=name) for name in ('ana', 'ben'))
        # ana has a profile and follows ben. ben never got a profile.
        profile = self.old.get_model('account', 'Profile').objects.create(user=ana, dp='')
        profile.following.add(ben)
        Message = self.old.get_model('chat_message', 'Message')
        in_group, direct = (Message.objects.create(msg=m, sender=ana, receiver=ben) for m in ('group', 'direct'))
        group = self.old.get_model('chat_message', 'Group').objects.create(name='Trip', admin=ana)
        group.messages.add(in_group)
        second = self.old.get_model('chat_message', 'Group').objects.create(name='Work', admin=ben)
        second.messages.add(in_group)
        post = self.old.get_model('post', 'Post').objects.create(user=ana, description='Hi', image='a.png')
        self.old.get_model('post', 'Comments').objects.create(user=ben, post=post, text=None)
        for _ in range(2):
            self.old.get_model('post', 'Feed').objects.create(user=ben, posts=post)

        new = self.migrate(self.latest)

        ben_profile = new.get_model('account', 'Profile').objects.get(user_id=ben.id)
        self.assertEqual(list(ben_profile.followers.values_list('username', flat=True)), ['ana'])
        Message = new.get_model('chat_message', 'Message')
        self.assertEqual(Message.objects.get(id=in_group.id).group_id, group.id)
        self.assertIsNone(Message.objects.get(id=in_group.id).receiver_id)
        self.assertEqual(Message.objects.get(id=direct.id).receiver_id, ben.id)
        copy = Message.objects.get(group_id=second.id)
        self.assertEqual((copy.msg, copy.created_at), ('group', in_group.created_at))
        Group = new.get_model('chat_message', 'Group')
        self.assertEqual(Group.objects.get(id=group.id).members.get().username, 'ana')
        self.assertEqual(new.get_model('post', 'Feed').objects.count(), 1)
        self.assertEqual(new.get_model('post', 'Comments').objects.get().text, '')
