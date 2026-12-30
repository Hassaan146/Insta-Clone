from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Q
from rest_framework import generics, permissions, status
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsOwnerOrReadOnly

from .models import Comments, Post
from .serializers import CommentSerializer, PostSerializer


def posts_for(user):
    """Posts with their counts, in one query however many posts there are."""
    liked = Post.liked_by.through.objects.filter(post_id=OuterRef('pk'), user_id=user.id)
    return Post.objects.select_related('user').annotate(
        likes_count=Count('liked_by', distinct=True),
        comments_count=Count('comments', distinct=True),
        liked_by_me=Exists(liked),
    ).order_by('-created_at', '-id')


class PostListAPI(generics.ListCreateAPIView):
    """Your own posts, newest first."""
    serializer_class = PostSerializer

    def get_queryset(self):
        return posts_for(self.request.user).filter(user=self.request.user)

    @transaction.atomic  # the post and its feed rows are saved together
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class PostDetailAPI(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
    lookup_url_kwarg = 'id'

    def get_queryset(self):
        return posts_for(self.request.user)


class LikeAPI(APIView):
    """POST to like, DELETE to unlike. Repeating either is harmless."""

    def post(self, request, id):
        get_object_or_404(Post, id=id).liked_by.add(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request, id):
        get_object_or_404(Post, id=id).liked_by.remove(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CommentListAPI(generics.ListCreateAPIView):
    serializer_class = CommentSerializer

    def get_queryset(self):
        post = get_object_or_404(Post, id=self.kwargs['id'])
        return post.comments.select_related('user').order_by('created_at', 'id')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, post=get_object_or_404(Post, id=self.kwargs['id']))


class CommentAPI(generics.DestroyAPIView):
    """A comment can be deleted by its writer or by the owner of the post."""
    lookup_url_kwarg = 'id'

    def get_queryset(self):
        return Comments.objects.filter(Q(user=self.request.user) | Q(post__user=self.request.user))


class FeedAPI(generics.ListAPIView):
    """Posts from the people you follow, newest first."""
    serializer_class = PostSerializer

    def get_queryset(self):
        return posts_for(self.request.user).filter(
            id__in=self.request.user.feed.values('posts_id'),
            # Also checked here, in case a post was being shared while you unfollowed.
            user__in=self.request.user.user_followers.values('user_id'),
        )
