from django.db import migrations


def move_group_messages(apps, schema_editor):
    """A message listed in a group belongs to that group. One listed in several is copied to each."""
    Group = apps.get_model('chat_message', 'Group')
    Message = apps.get_model('chat_message', 'Message')
    for group in Group.objects.order_by('id'):
        # An admin outside the member list could no longer open the group.
        if group.admin_id:
            group.members.add(group.admin_id)
        for message in group.messages.all():
            if message.group_id is None:
                Message.objects.filter(id=message.id).update(group=group, receiver=None)
            else:
                copy = Message.objects.create(msg=message.msg, sender_id=message.sender_id, group=group)
                Message.objects.filter(id=copy.id).update(created_at=message.created_at)


class Migration(migrations.Migration):

    dependencies = [
        ('chat_message', '0002_group_messages'),
    ]

    operations = [
        migrations.RunPython(move_group_messages, migrations.RunPython.noop),
    ]
