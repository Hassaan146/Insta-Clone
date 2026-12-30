# Insta Clone

The backend of an Instagram-style app: accounts, posts, a follower feed, 24-hour stories, and live group chat.

Built with **Django REST Framework**, **Django Channels** (WebSockets), **Celery**, and **Redis**. It is an API only, with no web page.

## What it does

| Part | Details |
| --- | --- |
| Accounts | Register, log in, log out with JWT. Refresh tokens rotate, and logging out cancels them. Sign-in is limited to 10 tries a minute |
| Posts | Text or image, likes, comments. Only the owner can edit or delete |
| Feed | Filled when someone you follow posts, so opening it takes 2 queries however many posts it holds |
| Stories | Visible to followers for 24 hours. An hourly Celery task deletes old ones and their images |
| Messages | Direct messages by API, group chat live over WebSockets with saved history |

## Run it

Needs Python 3.10 or newer. SQLite is used unless you set `DATABASE_URL`.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
cd core
python manage.py migrate
python manage.py runserver
```

Story cleanup also needs Redis. Set `REDIS_URL=redis://localhost:6379/0` in `.env`, then run:

```bash
celery -A core worker --beat -l info
```

## API

Send `Authorization: Bearer <access token>` with every request except register, login, and refresh. Lists come in pages of 20.

| Address | Methods | Use |
| --- | --- | --- |
| `/account/register/` `/account/login/` | POST | Get `access` and `refresh` tokens |
| `/account/token/refresh/` `/account/logout/` | POST | Renew or cancel a token |
| `/account/profile/` | GET, PATCH | Your profile |
| `/account/profile/<id>/` | GET | Someone's profile |
| `/account/users/<username>/follow/` | POST, DELETE | Follow, unfollow |
| `/posts/feed/` | GET | Posts from people you follow |
| `/posts/post/` `/posts/post/<id>/` | GET, POST, PATCH, DELETE | Posts |
| `/posts/post/<id>/like/` | POST, DELETE | Like, unlike |
| `/posts/post/<id>/comments/` | GET, POST | Comments |
| `/posts/comments/<id>/` | DELETE | Delete a comment |
| `/story/stories/` `/story/stories/<id>/` | GET, POST, DELETE | Stories |
| `/story/stories/<id>/like/` | POST, DELETE | Like a story |
| `/messages/messages/user/<username>/` | GET, POST | Direct messages |
| `/messages/messages/<id>/` | GET, PATCH, DELETE | A message you sent |
| `/messages/groups/` `/messages/groups/<id>/` | GET, POST, PATCH, DELETE | Groups |
| `/messages/groups/<id>/messages/` `/leave/` | GET, POST | History, leave |

### Live chat

```js
const chat = new WebSocket(`ws://localhost:8000/ws/chat/${groupId}`, ['jwt', accessToken]);
chat.onmessage = (event) => console.log(JSON.parse(event.data));
chat.onopen = () => chat.send(JSON.stringify({ message: 'Hello' }));
```

The token travels as a subprotocol, so it stays out of access logs. The server closes the connection with `4401` if you are not signed in and `4403` if you are not in the group. Each connection can send 10 messages in 10 seconds.

## Tests

```bash
cd core && DEBUG=true python manage.py test
```

45 tests cover permissions, feed queries, story expiry, WebSocket sign-in, and upgrading old data. GitHub Actions runs them on PostgreSQL 16 and Redis 7, and checks that a real Celery worker runs the cleanup task.

## Limits

- The feed starts with posts made after you follow someone.
- A very popular account writes one feed row per follower for each post. That is fine at this size, not at Instagram's.
- An open chat connection stays signed in until it closes, even after its token expires.
- Logging out cancels the refresh token. The short access token still works until it expires, at most 5 minutes.
- With `REDIS_URL` set, signing in needs Redis to be up, because the attempt limit is counted there.
- Uploaded images are kept on local disk. Limit the request size in the web server in front of the app.
- Stop the old version before upgrading from the first release: its tables change.
