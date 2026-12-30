from core.testing import PASSWORD, ApiTestCase

from .models import Profile

NEW = {'username': 'zoe', 'password': PASSWORD}


class SignInTests(ApiTestCase):
    def login(self, password=PASSWORD):
        return self.client.post('/account/login/', {'username': 'ana', 'password': password})

    def test_register_creates_a_profile_and_never_returns_the_password(self):
        response = self.client.post('/account/register/', NEW)
        self.assertEqual(response.status_code, 201)
        self.assertNotIn('password', response.data['user'])
        self.assertTrue(Profile.objects.filter(user__username='zoe').exists())
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        self.assertEqual(self.client.get('/account/profile/').data['user'], 'zoe')

    def test_register_refuses_weak_passwords_and_taken_names(self):
        self.assertEqual(self.client.post('/account/register/', {**NEW, 'password': '12345'}).status_code, 400)
        self.assertEqual(self.client.post('/account/register/', {**NEW, 'username': 'ana'}).status_code, 400)

    def test_wrong_password_is_401(self):
        self.assertEqual(self.login('nope').status_code, 401)
        self.assertEqual(self.login().status_code, 200)

    def test_login_attempts_are_limited(self):
        codes = [self.login('nope').status_code for _ in range(11)]
        self.assertEqual(codes, [401] * 10 + [429])

    def test_logout_ends_the_session(self):
        tokens = self.login().data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        self.assertEqual(self.client.post('/account/logout/', {'refresh': tokens['refresh']}).status_code, 204)
        response = self.client.post('/account/token/refresh/', {'refresh': tokens['refresh']})
        self.assertEqual(response.status_code, 401)

    def test_logout_needs_your_own_valid_token(self):
        refresh = self.login().data['refresh']
        self.assertEqual(self.as_ben.post('/account/logout/', {'refresh': refresh}).status_code, 400)
        for body in ({}, [], {'refresh': None}):
            self.assertEqual(self.as_ben.post('/account/logout/', body, format='json').status_code, 400)

    def test_everything_else_needs_a_token(self):
        for url in ('/account/profile/', '/posts/feed/', '/posts/post/', '/story/stories/', '/messages/groups/'):
            self.assertEqual(self.client.get(url).status_code, 401, url)


class ProfileTests(ApiTestCase):
    def test_edit_own_profile_only(self):
        self.assertEqual(self.as_ana.patch('/account/profile/', {'bio': 'Hi'}).data['bio'], 'Hi')
        url = f'/account/profile/{self.ana.profile.id}/'
        self.assertEqual(self.as_ben.get(url).data['bio'], 'Hi')
        self.assertEqual(self.as_ben.patch(url, {'bio': 'x'}).status_code, 405)
        self.assertEqual(self.as_ben.get('/account/profile/9999/').status_code, 404)

    def test_follow_and_unfollow(self):
        for _ in range(2):
            self.assertEqual(self.as_ben.post('/account/users/ana/follow/').status_code, 204)
        self.assertEqual(self.as_ana.get('/account/profile/').data['followers_count'], 1)
        self.assertEqual(self.as_ben.get('/account/profile/').data['following_count'], 1)
        self.as_ben.delete('/account/users/ana/follow/')
        self.assertEqual(self.as_ana.get('/account/profile/').data['followers_count'], 0)

    def test_cannot_follow_yourself_or_nobody(self):
        self.assertEqual(self.as_ana.post('/account/users/ana/follow/').status_code, 400)
        self.assertEqual(self.as_ana.post('/account/users/ghost/follow/').status_code, 404)
