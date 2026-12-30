from django.db.models import Count
from rest_framework import generics, permissions, status
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsOwnerOrReadOnly

from .models import Story
from .serializers import StorySerializer


def stories_for(user):
    # The filter for visible stories stays in a subquery, so it cannot change the counts.
    visible = Story.objects.visible_to(user).values('id')
    return Story.objects.filter(id__in=visible).select_related('user').annotate(
        likes_count=Count('liked_by', distinct=True),
        views_count=Count('viewed_by', distinct=True),
    ).order_by('-id')


class StoryListAPI(generics.ListCreateAPIView):
    serializer_class = StorySerializer

    def get_queryset(self):
        return stories_for(self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class StoryDetailAPI(generics.RetrieveDestroyAPIView):
    serializer_class = StorySerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
    lookup_url_kwarg = 'id'

    def get_queryset(self):
        return stories_for(self.request.user)

    def retrieve(self, request, *args, **kwargs):
        story = self.get_object()
        if story.user_id != request.user.id:
            story.viewed_by.add(request.user)
            story = self.get_object()
        return Response(self.get_serializer(story).data)


class StoryLikeAPI(APIView):
    def post(self, request, id):
        get_object_or_404(stories_for(request.user), id=id).liked_by.add(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request, id):
        request.user.story_likes.remove(*Story.objects.filter(id=id))
        return Response(status=status.HTTP_204_NO_CONTENT)
