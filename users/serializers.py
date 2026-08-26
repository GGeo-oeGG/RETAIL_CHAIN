from rest_framework import serializers

from users.models import CustomUser


class CustomUserSerializer(serializers.ModelSerializer):
    """ Сериализатор пользователя. """

    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = CustomUser
        fields = ["username", "id", "full_name", "email", "phone_number", "created_at", "password"]

    def create(self, validated_data):
        return CustomUser.objects.create_user(**validated_data)
