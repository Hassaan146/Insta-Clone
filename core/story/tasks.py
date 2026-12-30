from celery import shared_task

from .models import Story


@shared_task
def delete_expired_stories():
    """Runs every hour. Stories are already hidden after 24 hours; this frees the storage."""
    _, deleted = Story.objects.expired().delete()
    return deleted.get('story.Story', 0)
