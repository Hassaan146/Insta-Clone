from django.conf import settings
from django.db import migrations, models

import core.validators


def fill_empty_comments(apps, schema_editor):
    apps.get_model('post', 'Comments').objects.filter(text=None).update(text='')


class Migration(migrations.Migration):

    # PostgreSQL cannot change a table in the same transaction that just updated its rows.
    atomic = False

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('post', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(fill_empty_comments, migrations.RunPython.noop),
        migrations.AlterField(model_name='comments', name='text', field=models.TextField()),
        migrations.AlterField(
            model_name='post', name='description', field=models.TextField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name='post',
            name='image',
            field=models.ImageField(blank=True, null=True, upload_to='images/',
                                    validators=[core.validators.validate_image_size]),
        ),
        migrations.AlterField(
            model_name='post',
            name='liked_by',
            field=models.ManyToManyField(blank=True, related_name='post_likes', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddConstraint(
            model_name='feed',
            constraint=models.UniqueConstraint(fields=('user', 'posts'), name='one_feed_entry_per_post'),
        ),
    ]
