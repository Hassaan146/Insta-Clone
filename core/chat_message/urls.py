from django.urls import path

from .views import ConversationAPI, GroupAPI, GroupListAPI, GroupMessagesAPI, LeaveGroupAPI, MessageAPI

urlpatterns = [
    path('messages/user/<str:username>/', ConversationAPI.as_view(), name='conversation'),
    path('messages/<int:id>/', MessageAPI.as_view(), name='message'),
    path('groups/', GroupListAPI.as_view(), name='groups'),
    path('groups/<int:id>/', GroupAPI.as_view(), name='group'),
    path('groups/<int:id>/leave/', LeaveGroupAPI.as_view(), name='group_leave'),
    path('groups/<int:id>/messages/', GroupMessagesAPI.as_view(), name='group_messages'),
]
