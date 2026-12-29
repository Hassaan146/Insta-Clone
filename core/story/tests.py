from datetime import timedelta

from django.core.files.storage import default_storage
from django.utils import timezone

from core.testing import ApiTestCase, make_image

from .models import Story
from .tasks import delete_expired_stories


class StoryTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.ana.profile.followers.add(self.ben)
        response = self.as_ana.post('/story/stories/', {'image': make_image()})
        self.assertEqual(response.status_code, 201)
        self.story = Story.objects.get()
        self.url = f'/story/stories/{self.story.id}/'

    def make_old(self):
        Story.objects.update(created_at=timezone.now() - timedelta(hours=25))

    def test_only_you_and_your_followers_see_a_story(self):
        self.assertEqual(self.as_ben.get('/story/stories/').data['count'], 1)
        self.assertEqual(self.as_eve.get('/story/stories/').data['count'], 0)
        self.assertEqual(self.as_eve.get(self.url).status_code, 404)
        self.assertEqual(self.as_eve.post(self.url + 'like/').status_code, 404)

    def test_views_count_each_person_once_and_skip_the_owner(self):
        for client in (self.as_ben, self.as_ben, self.as_ana):
            data = client.get(self.url).data
        self.assertEqual(data['views_count'], 1)

    def test_likes(self):
        self.as_ben.post(self.url + 'like/')
        self.assertEqual(self.as_ana.get(self.url).data['likes_count'], 1)
        self.as_ben.delete(self.url + 'like/')
        self.assertEqual(self.as_ana.get(self.url).data['likes_count'], 0)

    def test_only_the_owner_can_delete(self):
        self.assertEqual(self.as_ben.delete(self.url).status_code, 403)
        self.assertEqual(self.as_ana.delete(self.url).status_code, 204)

    def test_expired_story_is_hidden_before_the_cleanup_runs(self):
        self.make_old()
        self.assertEqual(self.as_ana.get(self.url).status_code, 404)

    def test_cleanup_deletes_expired_stories_and_their_images(self):
        self.as_ana.post('/story/stories/', {'image': make_image('new.png')})
        Story.objects.filter(id=self.story.id).update(created_at=timezone.now() - timedelta(hours=25))
        self.assertEqual(delete_expired_stories(), 1)
        self.assertEqual(Story.objects.count(), 1)
        self.assertFalse(default_storage.exists(self.story.image.name))
