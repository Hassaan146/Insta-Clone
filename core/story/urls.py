from django.urls import path

from .views import StoryDetailAPI, StoryLikeAPI, StoryListAPI

urlpatterns = [
    path('stories/', StoryListAPI.as_view(), name='stories'),
    path('stories/<int:id>/', StoryDetailAPI.as_view(), name='story'),
    path('stories/<int:id>/like/', StoryLikeAPI.as_view(), name='story_like'),
]
