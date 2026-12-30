from django.test import override_settings

from core.testing import ApiTestCase, make_image

from .models import Comments, Feed, Post


class PostTests(ApiTestCase):
    def post(self, client=None, text='Hello'):
        return (client or self.as_ana).post('/posts/post/', {'description': text})

    def test_create_with_text_or_image(self):
        self.assertEqual(self.post().status_code, 201)
        self.assertEqual(self.as_ana.post('/posts/post/', {'image': make_image()}).status_code, 201)
        self.assertEqual(self.as_ana.post('/posts/post/', {'description': '  '}).status_code, 400)

    @override_settings(MAX_IMAGE_BYTES=10)
    def test_large_images_are_refused(self):
        self.assertEqual(self.as_ana.post('/posts/post/', {'image': make_image()}).status_code, 400)

    def test_only_the_owner_can_edit_or_delete(self):
        url = f"/posts/post/{self.post().data['id']}/"
        self.assertEqual(self.as_ben.get(url).status_code, 200)
        self.assertEqual(self.as_ben.patch(url, {'description': 'x'}).status_code, 403)
        self.assertEqual(self.as_ben.delete(url).status_code, 403)
        self.assertEqual(self.as_ana.patch(url, {'description': 'Edited'}).data['description'], 'Edited')
        self.assertEqual(self.as_ana.delete(url).status_code, 204)

    def test_likes_and_comments_are_counted(self):
        url = f"/posts/post/{self.post().data['id']}/"
        for client in (self.as_ben, self.as_ben, self.as_eve):
            client.post(url + 'like/')
        for _ in range(3):
            self.assertEqual(self.as_ben.post(url + 'comments/', {'text': 'Nice'}).status_code, 201)
        data = self.as_ben.get(url).data
        self.assertEqual((data['likes_count'], data['comments_count'], data['liked_by_me']), (2, 3, True))
        self.as_ben.delete(url + 'like/')
        self.assertEqual(self.as_ben.get(url).data['likes_count'], 1)

    def test_comment_can_be_deleted_by_its_writer_or_the_post_owner(self):
        post = Post.objects.create(user=self.ana, description='Hi')
        for client, code in ((self.as_eve, 404), (self.as_ben, 204), (self.as_ana, 204)):
            comment = Comments.objects.create(user=self.ben, post=post, text='Nice')
            self.assertEqual(client.delete(f'/posts/comments/{comment.id}/').status_code, code)

    def test_empty_comment_and_missing_post(self):
        post = Post.objects.create(user=self.ana, description='Hi')
        self.assertEqual(self.as_ben.post(f'/posts/post/{post.id}/comments/', {'text': ''}).status_code, 400)
        self.assertEqual(self.as_ben.post('/posts/post/999/comments/', {'text': 'x'}).status_code, 404)
        self.assertEqual(self.as_ben.get('/posts/post/999/comments/').status_code, 404)


class FeedTests(ApiTestCase):
    def feed(self):
        return [p['description'] for p in self.as_ben.get('/posts/feed/').data['results']]

    def test_feed_has_posts_of_followed_people_newest_first(self):
        self.ana.profile.followers.add(self.ben)
        for user, text in ((self.ana, 'one'), (self.eve, 'other'), (self.ana, 'two')):
            Post.objects.create(user=user, description=text)
        self.assertEqual(self.feed(), ['two', 'one'])

    def test_unfollowing_clears_the_feed(self):
        self.ana.profile.followers.add(self.ben)
        Post.objects.create(user=self.ana, description='one')
        self.as_ben.delete('/account/users/ana/follow/')
        self.assertEqual(self.feed(), [])
        self.assertFalse(Feed.objects.exists())

    def test_a_feed_row_left_after_unfollowing_is_not_shown(self):
        post = Post.objects.create(user=self.ana, description='late')
        Feed.objects.create(user=self.ben, posts=post)
        self.assertEqual(self.feed(), [])

    def test_feed_uses_two_queries_for_any_number_of_posts(self):
        self.ana.profile.followers.add(self.ben)
        for n in range(15):
            Post.objects.create(user=self.ana, description=str(n))
        with self.assertNumQueries(2):  # one count for the pages, one for the posts
            self.assertEqual(len(self.feed()), 15)
