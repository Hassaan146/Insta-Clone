# Insta Clone

An Instagram-style social backend built with **Django REST Framework**, with **real-time chat over Django Channels** and **Celery** for background tasks.

## Features

- **Profiles** — one-to-one with the auth user: bio, display picture, and follower/following relationships (`ManyToMany`)
- **Direct messages** — user-to-user messages with timestamps
- **Group chats** — named groups with an image, description, member list, an admin, and shared message history
- **Real-time delivery** — WebSocket consumers (`chat_message/consumers.py` + `routing.py`) running through the ASGI stack
- **REST API** — DRF serializers and views expose accounts and chat as JSON endpoints
- **Background processing** — Celery wired in via `core/celery.py`

## Project layout

```
core/
  account/       # Profile model, serializers, API views
  chat_message/  # Message + Group models, WebSocket consumers, routing, API
  core/          # settings, urls, asgi (Channels), celery app
```

## Tech stack

- **Django + Django REST Framework**
- **Django Channels** (ASGI) for WebSockets
- **Celery** for async tasks (requires a broker such as Redis)
- **SQLite** for storage, media uploads for profile pictures and group images

## Running locally

```bash
pip install django djangorestframework channels celery redis pillow
cd core
python manage.py migrate
python manage.py runserver
```

For real-time chat and background tasks, also run Redis and a Celery worker:

```bash
celery -A core worker -l info
```
