from rest_framework import serializers

from .models import Comments, Post


class CommentSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Comments
        fields = ['id', 'user', 'text', 'created_at']


class PostSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source='user.username', read_only=True)
    likes_count = serializers.IntegerField(read_only=True, default=0)
    comments_count = serializers.IntegerField(read_only=True, default=0)
    liked_by_me = serializers.BooleanField(read_only=True, default=False)

    class Meta:
        model = Post
        fields = ['id', 'user', 'description', 'image', 'created_at',
                  'likes_count', 'comments_count', 'liked_by_me']

    def validate(self, data):
        def value(name):
            return data.get(name, getattr(self.instance, name, None))
        if not value('image') and not (value('description') or '').strip():
            raise serializers.ValidationError('A post needs an image or a description.')
        return data
