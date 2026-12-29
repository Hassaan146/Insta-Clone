from django.urls import path

from .views import CommentAPI, CommentListAPI, FeedAPI, LikeAPI, PostDetailAPI, PostListAPI

urlpatterns = [
    path('feed/', FeedAPI.as_view(), name='feed'),
    path('post/', PostListAPI.as_view(), name='posts'),
    path('post/<int:id>/', PostDetailAPI.as_view(), name='post'),
    path('post/<int:id>/like/', LikeAPI.as_view(), name='post_like'),
    path('post/<int:id>/comments/', CommentListAPI.as_view(), name='comments'),
    path('comments/<int:id>/', CommentAPI.as_view(), name='comment'),
]
