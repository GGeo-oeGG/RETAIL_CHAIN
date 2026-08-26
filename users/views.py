from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter
from rest_framework.generics import CreateAPIView, DestroyAPIView, RetrieveAPIView, RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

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
    """ Просмотр данных пользователя. """

    filter_backends = [DjangoFilterBackend, OrderingFilter, ]
    permission_classes = [IsAuthenticated, ]
    serializer_class = CustomUserSerializer

    def get_queryset(self):
        return CustomUser.objects.filter(id=self.request.user.id)


class DeleteCustomUser(DestroyAPIView):
    """ Удаление пользователя. """

    permission_classes = [IsAuthenticated]
    serializer_class = CustomUserSerializer

    def get_queryset(self):
        return CustomUser.objects.filter(id=self.request.user.id, is_deleted=False)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_deleted = True
        instance.save()
        return Response({"detail": "Пользователь деактивирован."})
