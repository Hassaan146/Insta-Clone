from django.contrib.auth.models import User
from django.db import models
from django.db.models import Q
from django.db.models.signals import post_delete
from django.dispatch import receiver as on_signal

from core.validators import validate_image_size

MAX_LENGTH = 2000


class Group(models.Model):
    name = models.CharField(max_length=255, unique=True)
    image = models.ImageField(upload_to='image/', null=True, blank=True, validators=[validate_image_size])
    description = models.TextField(null=True, blank=True)
    members = models.ManyToManyField(User, related_name="group_members")
    admin = models.ForeignKey(User, related_name="group_admin", on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


@on_signal(post_delete, sender=Group)
def delete_group_image(sender, instance, **kwargs):
    instance.image.delete(save=False)


class Message(models.Model):
    """Sent either to one person or to one group."""
    msg = models.TextField(max_length=MAX_LENGTH)
    sender = models.ForeignKey(User, related_name="message_sender", on_delete=models.CASCADE)
    receiver = models.ForeignKey(User, related_name="message_receiver", on_delete=models.CASCADE,
                                 null=True, blank=True)
    group = models.ForeignKey(Group, related_name="messages", on_delete=models.CASCADE, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(receiver__isnull=True, group__isnull=False) | Q(receiver__isnull=False, group__isnull=True),
                name='message_has_one_destination',
            )
        ]

    def __str__(self):
        return self.msg
