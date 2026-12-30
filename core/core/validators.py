from django.conf import settings
from django.core.exceptions import ValidationError


def validate_image_size(image):
    if image.size > settings.MAX_IMAGE_BYTES:
        raise ValidationError(f'Images can be at most {settings.MAX_IMAGE_BYTES // 1024 // 1024} MB.')
