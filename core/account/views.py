from django.contrib.auth.models import User
from django.db import transaction
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from post.models import Feed

from .models import Profile
from .serializers import ProfileSerializer, UserRegisterSerializer


class RegisterAPI(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            refresh = RefreshToken.for_user(serializer.save())
        return Response(
            {'user': serializer.data, 'access': str(refresh.access_token), 'refresh': str(refresh)},
            status=status.HTTP_201_CREATED,
        )


class LoginAPI(TokenObtainPairView):
    """Returns `access` and `refresh`, or 401."""
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'


class LogoutAPI(APIView):
    def post(self, request):
        try:
            token = RefreshToken(request.data['refresh'])
        except (TokenError, KeyError, TypeError):
            raise ValidationError({'refresh': ['This token is not valid.']})
        if str(token.get('user_id')) != str(request.user.id):
            raise ValidationError({'refresh': ['This token is not valid.']})
        token.blacklist()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MyProfileAPI(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer

    def get_object(self):
        return Profile.objects.get_or_create(user=self.request.user)[0]


class ProfileAPI(generics.RetrieveAPIView):
    serializer_class = ProfileSerializer
    queryset = Profile.objects.select_related('user')
    lookup_url_kwarg = 'id'


class FollowAPI(APIView):
    """POST to follow, DELETE to unfollow. Repeating either is harmless."""

    def post(self, request, username):
        target = get_object_or_404(User, username=username)
        if target == request.user:
            raise ValidationError('You cannot follow yourself.')
        target.profile.followers.add(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request, username):
        target = get_object_or_404(User, username=username)
        target.profile.followers.remove(request.user)
        Feed.objects.filter(user=request.user, posts__user=target).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
