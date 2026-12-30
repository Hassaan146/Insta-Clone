import django.db.models.deletion
from django.db import migrations, models
from django.db.models import Q

import core.validators


class Migration(migrations.Migration):

    dependencies = [
        ('chat_message', '0003_move_group_messages'),
    ]

    operations = [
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
