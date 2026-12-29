from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q
from rest_framework import generics, permissions, status
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from .consumers import room_name
from .models import Group, Message
from .serializers import GroupSerializer, MessageSerializer


def disconnect_members(group_id, user_ids):
    """Close the open chat connections of people who are no longer in the group."""
    layer = get_channel_layer()
    for user_id in user_ids:
        async_to_sync(layer.group_send)(room_name(group_id), {'type': 'member.removed', 'user_id': user_id})


class ConversationAPI(generics.ListCreateAPIView):
    """Messages between you and one other person, newest first."""
    serializer_class = MessageSerializer

    def get_other(self):
        return get_object_or_404(User, username=self.kwargs['username'])

    def get_queryset(self):
        me, other = self.request.user, self.get_other()
        return Message.objects.filter(
            Q(sender=me, receiver=other) | Q(sender=other, receiver=me)
        ).select_related('sender', 'receiver').order_by('-created_at', '-id')

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user, receiver=self.get_other())


class MessageAPI(generics.RetrieveUpdateDestroyAPIView):
    """Edit or delete a message you sent."""
    serializer_class = MessageSerializer
    lookup_url_kwarg = 'id'

    def get_queryset(self):
        return Message.objects.filter(sender=self.request.user).select_related('sender', 'receiver')


class IsGroupAdminOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.method in SAFE_METHODS or obj.admin_id == request.user.id


class GroupListAPI(generics.ListCreateAPIView):
    """The groups you are in. Whoever creates a group becomes its admin and first member."""
    serializer_class = GroupSerializer

    def get_queryset(self):
        return self.request.user.group_members.select_related('admin').prefetch_related('members').order_by('-id')

    @transaction.atomic
    def perform_create(self, serializer):
        serializer.save(admin=self.request.user).members.add(self.request.user)


class GroupAPI(generics.RetrieveUpdateDestroyAPIView):
    """Members can read a group. Only its admin can change it."""
    serializer_class = GroupSerializer
    permission_classes = [permissions.IsAuthenticated, IsGroupAdminOrReadOnly]
    lookup_url_kwarg = 'id'

    def get_queryset(self):
        return Group.objects.filter(members=self.request.user)

    def perform_update(self, serializer):
        before = set(serializer.instance.members.values_list('id', flat=True))
        with transaction.atomic():
            group = serializer.save()
            group.members.add(self.request.user)
        disconnect_members(group.id, before - set(group.members.values_list('id', flat=True)))


class LeaveGroupAPI(APIView):
    def post(self, request, id):
        group = get_object_or_404(Group, id=id, members=request.user)
        with transaction.atomic():
            group.members.remove(request.user)
            if group.admin_id == request.user.id:
                # Hand the group to someone who is still in it.
                group.admin = group.members.order_by('id').first()
                group.save(update_fields=['admin'])
        disconnect_members(group.id, [request.user.id])
        return Response(status=status.HTTP_204_NO_CONTENT)


class GroupMessagesAPI(generics.ListAPIView):
    """History of a group chat, newest first. New messages are sent over the WebSocket."""
    serializer_class = MessageSerializer

    def get_queryset(self):
        group = get_object_or_404(Group, id=self.kwargs['id'], members=self.request.user)
        return group.messages.select_related('sender', 'receiver').order_by('-created_at', '-id')
