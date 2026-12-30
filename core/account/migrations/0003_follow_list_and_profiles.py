from django.conf import settings
from django.db import migrations


def keep_follows_and_add_profiles(apps, schema_editor):
    """Copy the old "following" lists into "followers", and give every user a profile."""
    Profile = apps.get_model('account', 'Profile')
    User = apps.get_model('auth', 'User')
    for user in User.objects.filter(profile__isnull=True):
        Profile.objects.create(user=user)
    for profile in Profile.objects.all():
        for followed in profile.following.exclude(id=profile.user_id):
            Profile.objects.get(user_id=followed.id).followers.add(profile.user_id)


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('account', '0002_alter_profile_bio_alter_profile_dp'),
    ]

    operations = [
        migrations.RunPython(keep_follows_and_add_profiles, migrations.RunPython.noop),
    ]
