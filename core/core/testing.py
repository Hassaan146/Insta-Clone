from io import BytesIO

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APIClient, APITestCase

PASSWORD = 'correct-horse-9'


def make_user(name):
    return User.objects.create_user(name, password=PASSWORD)


def make_image(name='photo.png'):
    data = BytesIO()
    Image.new('RGB', (4, 4), 'teal').save(data, 'PNG')
    return SimpleUploadedFile(name, data.getvalue(), 'image/png')


@override_settings(
    # Never the real cache: these tests empty it.
    CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}},
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
    STORAGES={
        'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
    },
)
class ApiTestCase(APITestCase):
    """Three users and a signed-in client for each: `self.ana`, `self.as_ana`, and so on."""

    def setUp(self):
        cache.clear()
        for name in ('ana', 'ben', 'eve'):
            user = make_user(name)
            client = APIClient()
            client.force_authenticate(user)
            setattr(self, name, user)
            setattr(self, f'as_{name}', client)
