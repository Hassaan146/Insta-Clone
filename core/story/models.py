from datetime import timedelta

from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils import timezone

from core.validators import validate_image_size

LIFETIME = timedelta(hours=24)


class StoryQuerySet(models.QuerySet):
    def active(self):
        return self.filter(created_at__gt=timezone.now() - LIFETIME)

    def expired(self):
        return self.filter(created_at__lte=timezone.now() - LIFETIME)

    def visible_to(self, user):
        """Your own stories and those of the people you follow."""
        return self.active().filter(models.Q(user=user) | models.Q(user__profile__in=user.user_followers.all()))


class Story(models.Model):
    image = models.ImageField(upload_to='story/', validators=[validate_image_size])
    user = models.ForeignKey(User, related_name="story_user", on_delete=models.CASCADE)
    liked_by = models.ManyToManyField(User, related_name="story_likes", blank=True)
    viewed_by = models.ManyToManyField(User, related_name="story_views", blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    objects = StoryQuerySet.as_manager()

    def __str__(self):
        return self.user.username


@receiver(post_delete, sender=Story)
def delete_story_image(sender, instance, **kwargs):
    instance.image.delete(save=False)
