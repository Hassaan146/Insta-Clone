from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import FollowAPI, LoginAPI, LogoutAPI, MyProfileAPI, ProfileAPI, RegisterAPI

urlpatterns = [
    path('register/', RegisterAPI.as_view(), name='register'),
    path('login/', LoginAPI.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('logout/', LogoutAPI.as_view(), name='logout'),
    path('profile/', MyProfileAPI.as_view(), name='my_profile'),
    path('profile/<int:id>/', ProfileAPI.as_view(), name='profile'),
    path('users/<str:username>/follow/', FollowAPI.as_view(), name='follow'),
]
