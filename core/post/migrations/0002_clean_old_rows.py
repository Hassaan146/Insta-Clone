from django.db import migrations


def clean_old_rows(apps, schema_editor):
    """The next migration allows no empty comments and no repeated feed rows."""
    apps.get_model('post', 'Comments').objects.filter(text=None).update(text='')
    Feed = apps.get_model('post', 'Feed')
    seen = set()
    for row_id, *pair in Feed.objects.order_by('id').values_list('id', 'user_id', 'posts_id'):
        if tuple(pair) in seen:
            Feed.objects.filter(id=row_id).delete()
        seen.add(tuple(pair))


class Migration(migrations.Migration):

    dependencies = [
        ('post', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(clean_old_rows, migrations.RunPython.noop),
    ]
