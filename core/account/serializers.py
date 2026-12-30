from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework import serializers

from .models import Profile


class UserRegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'username', 'password']
        extra_kwargs = {'password': {'write_only': True}}

    def validate(self, data):
        # Checked here because the rules compare the password with the other fields.
        try:
            validate_password(data['password'], user=User(**data))
        except ValidationError as error:
            raise serializers.ValidationError({'password': error.messages})
        return data

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class ProfileSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source='user.username', read_only=True)
    followers_count = serializers.IntegerField(source='followers.count', read_only=True)
    following_count = serializers.IntegerField(source='user.user_followers.count', read_only=True)

    class Meta:
        model = Profile
        fields = ['id', 'user', 'bio', 'dp', 'followers_count', 'following_count']
