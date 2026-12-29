import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
from django.db.models import Q

import core.validators


def move_group_messages(apps, schema_editor):
    """A message listed in a group belongs to that group, not to its old receiver."""
    Group = apps.get_model('chat_message', 'Group')
    for group in Group.objects.all():
        group.messages.update(group=group, receiver=None)


class Migration(migrations.Migration):

    # PostgreSQL cannot change a table in the same transaction that just updated its rows.
    atomic = False

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('chat_message', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='message',
            name='receiver',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE,
                                    related_name='message_receiver', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='message',
            name='group',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE,
                                    related_name='+', to='chat_message.group'),
        ),
        migrations.RunPython(move_group_messages, migrations.RunPython.noop),
        migrations.RemoveField(model_name='group', name='messages'),
        migrations.AlterField(
            model_name='message',
            name='group',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE,
                                    related_name='messages', to='chat_message.group'),
        ),
        migrations.AlterField(
            model_name='message',
            name='msg',
            field=models.TextField(max_length=2000),
        ),
        migrations.AlterField(
            model_name='group',
            name='image',
            field=models.ImageField(blank=True, null=True, upload_to='image/',
                                    validators=[core.validators.validate_image_size]),
        ),
        migrations.AddConstraint(
            model_name='message',
            constraint=models.CheckConstraint(
                condition=Q(receiver__isnull=True, group__isnull=False) | Q(receiver__isnull=False, group__isnull=True),
                name='message_has_one_destination',
            ),
        ),
    ]
