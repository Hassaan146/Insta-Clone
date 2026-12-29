from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from core.validators import validate_image_size


class Post(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="posts")
    description = models.TextField(null=True, blank=True)
    image = models.ImageField(upload_to='images/', null=True, blank=True, validators=[validate_image_size])
    created_at = models.DateTimeField(auto_now_add=True)
    liked_by = models.ManyToManyField(User, related_name="post_likes", blank=True)

    def __str__(self):
        return f"Post by {self.user.username}"


class Comments(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="comments")
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    liked_by = models.ManyToManyField(User, related_name="comments_like", blank=True)

    def __str__(self):
        return f"{self.user.username}-{self.text}"


class Feed(models.Model):
    """One row per follower per post, written when the post is created, so reading a feed is one lookup."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="feed")
    posts = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="posts")

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'posts'], name='one_feed_entry_per_post')]


@receiver(post_save, sender=Post)
def create_feed_entries(sender, instance, created, raw=False, **kwargs):
    if created and not raw:
        followers = instance.user.profile.followers.all()
        Feed.objects.bulk_create((Feed(user=f, posts=instance) for f in followers), batch_size=500)
