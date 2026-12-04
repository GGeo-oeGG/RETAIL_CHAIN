from django.db import IntegrityError
from rest_framework import status
from rest_framework.generics import UpdateAPIView
from rest_framework.response import Response

from retail_chain.models import ChainLink, Product
from retail_chain.serializers import ChainReadSerializer, ProductSerializer
from users.permissions import ActiveUserPermission


class BaseRestoreView(UpdateAPIView):
    """Базовое представление восстановления soft-deleted записи."""

    permission_classes = [ActiveUserPermission]
    conflict_message = "Нельзя восстановить запись: активная запись с таким названием уже существует."

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_deleted = False
        try:
            instance.save(update_fields=["is_deleted"])
        except IntegrityError:
            return Response({"detail": self.conflict_message}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(instance).data, status=status.HTTP_200_OK)


class RestoreChain(BaseRestoreView):
    """Восстановление удалённого элемента торговой цепи."""

    serializer_class = ChainReadSerializer
    queryset = ChainLink.objects.all()


class RestoreProduct(BaseRestoreView):
    """Восстановление удалённого продукта."""

    serializer_class = ProductSerializer
    queryset = Product.objects.all()
