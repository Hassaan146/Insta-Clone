from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from core.validators import validate_image_size


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    bio = models.TextField(blank=True, null=True)
    # "Who does X follow" is the same list read from the other side: x.user_followers
    followers = models.ManyToManyField(User, related_name="user_followers", blank=True)
    dp = models.ImageField(upload_to='images/', blank=True, null=True, validators=[validate_image_size])

    def __str__(self):
        return self.user.username


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, raw=False, **kwargs):
    if created and not raw:
        Profile.objects.create(user=instance)
