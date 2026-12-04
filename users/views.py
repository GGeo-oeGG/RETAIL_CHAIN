from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter
from rest_framework.generics import CreateAPIView, DestroyAPIView, RetrieveAPIView, RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated

from users.models import CustomUser
from users.serializers import CustomUserSerializer


class CreateCustomUser(CreateAPIView):
    """Создание пользователя."""

    permission_classes = [AllowAny]
    serializer_class = CustomUserSerializer


class UpdateCustomUser(RetrieveUpdateAPIView):
    """Редактирование пользователя."""

    filter_backends = [DjangoFilterBackend, OrderingFilter, ]
    permission_classes = [IsAuthenticated, ]
    serializer_class = CustomUserSerializer

    def get_queryset(self):
        return CustomUser.objects.filter(id=self.request.user.id)


class CustomUserDetail(RetrieveAPIView):
    """Просмотр данных пользователя."""

    filter_backends = [DjangoFilterBackend, OrderingFilter, ]
    permission_classes = [IsAuthenticated, ]
    serializer_class = CustomUserSerializer

    def get_queryset(self):
        return CustomUser.objects.filter(id=self.request.user.id)


class DeleteCustomUser(DestroyAPIView):
    """Удаление (деактивация) пользователя."""

    permission_classes = [IsAuthenticated]
    serializer_class = CustomUserSerializer

    def get_queryset(self):
        return CustomUser.objects.filter(id=self.request.user.id, is_deleted=False)

    def perform_destroy(self, instance):
        instance.is_deleted = True
        instance.is_active = False
        instance.save(update_fields=["is_deleted", "is_active"])
