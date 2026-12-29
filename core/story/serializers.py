from rest_framework import serializers

from .models import Story


class StorySerializer(serializers.ModelSerializer):
    likes_count = serializers.IntegerField(read_only=True, default=0)
    views_count = serializers.IntegerField(read_only=True, default=0)
    user = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Story
        fields = ['id', 'image', 'user', 'likes_count', 'views_count', 'created_at']
