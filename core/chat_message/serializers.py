from django.contrib.auth.models import User
from rest_framework import serializers

from .models import Group, Message


class MessageSerializer(serializers.ModelSerializer):
    sender = serializers.CharField(source='sender.username', read_only=True)
    receiver = serializers.CharField(source='receiver.username', read_only=True, default=None)

    class Meta:
        model = Message
        fields = ['id', 'msg', 'sender', 'receiver', 'group', 'created_at']
        read_only_fields = ['group']


class GroupSerializer(serializers.ModelSerializer):
    admin = serializers.CharField(source='admin.username', read_only=True, default=None)
    members = serializers.SlugRelatedField(
        slug_field='username', queryset=User.objects.all(), many=True, required=False
    )

    class Meta:
        model = Group
        fields = ['id', 'name', 'image', 'description', 'members', 'admin', 'created_at']
