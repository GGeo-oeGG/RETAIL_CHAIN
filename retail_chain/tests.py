from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from retail_chain.models import ChainLink, Product
from retail_chain.serializers import ChainReadSerializer, ProductSerializer
from users.models import CustomUser


class TestRetailChain(APITestCase):
    """Тесты моделей и представлений Retail Chain."""

    def setUp(self):
        self.client = APIClient()
        self.admin_user = CustomUser.objects.create_superuser(
            email="admin@example.com",
            password="testpassword",
            username="admin",
            full_name="Admin",
            is_employer=True,
        )
        self.client.force_authenticate(user=self.admin_user)

        self.product = Product.objects.create(name="Test Product", price=100.00)
        self.chain_link = ChainLink.objects.create(
            name="Test Link", person=self.admin_user, where_my_money=50.00
        )

    def test_create_product(self):
        """Создание продукта."""
        data = {"name": "New Product", "price": 150.00}

        response = self.client.post(reverse("retail_chain:product_create"), data=data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        new_product = Product.objects.get(name="New Product")
        self.assertIsNotNone(new_product)

    def test_update_product(self):
        """Обновление продукта."""
        data = {"name": "Updated Product Name"}

        response = self.client.patch(
            reverse("retail_chain:product_update", kwargs={"pk": self.product.pk}),
            data=data,
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        updated_product = Product.objects.get(pk=self.product.pk)
        self.assertEqual(updated_product.name, "Updated Product Name")

    def test_retrieve_product_detail(self):
        """Детальная информация продукта."""
        response = self.client.get(
            reverse("retail_chain:product_info", kwargs={"pk": self.product.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        serialized_data = ProductSerializer(instance=self.product).data
        self.assertDictEqual(response.data, serialized_data)

    def test_list_products(self):
        """Получение списка продуктов."""
        response = self.client.get(reverse("retail_chain:product_list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        products = Product.objects.filter(is_deleted=False)
        serialized_data = ProductSerializer(products, many=True).data
        self.assertListEqual(response.data["results"], serialized_data)

    def test_delete_product(self):
        """Удаление продукта."""
        response = self.client.delete(
            reverse("retail_chain:product_delete", kwargs={"pk": self.product.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        deleted_product = Product.objects.get(pk=self.product.pk)
        self.assertTrue(deleted_product.is_deleted)

    def test_deleted_product_hidden_in_chain_response(self):
        """Удалённый продукт не отображается в связанном участнике сети."""
        self.chain_link.product.add(self.product)
        self.product.is_deleted = True
        self.product.save(update_fields=["is_deleted"])

        response = self.client.get(
            reverse("retail_chain:chain_info", kwargs={"pk": self.chain_link.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["product"], [])

    def test_restore_product_put(self):
        """Восстановление продукта через PUT."""
        self.product.is_deleted = True
        self.product.save(update_fields=["is_deleted"])

        response = self.client.put(
            reverse("retail_chain:product_restore", kwargs={"pk": self.product.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertFalse(self.product.is_deleted)

    def test_create_product_with_same_name_after_soft_delete(self):
        """После soft delete имя продукта можно использовать повторно."""
        self.product.is_deleted = True
        self.product.save(update_fields=["is_deleted"])

        response = self.client.post(
            reverse("retail_chain:product_create"),
            data={"name": "Test Product", "price": 200.00},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_duplicate_active_product_name_rejected(self):
        """Активные продукты с одинаковым именем запрещены."""
        response = self.client.post(
            reverse("retail_chain:product_create"),
            data={"name": "Test Product", "price": 200.00},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_is_deleted_is_read_only(self):
        """Поле is_deleted нельзя изменить через обычный update."""
        response = self.client.patch(
            reverse("retail_chain:product_update", kwargs={"pk": self.product.pk}),
            data={"is_deleted": True},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertFalse(self.product.is_deleted)

    def test_create_chain_link(self):
        """Создание звена торговой цепи."""
        data = {
            "name": "New Chain Link",
            "person": self.admin_user.pk,
            "level": self.chain_link.pk,
            "email": "",
            "country": "Россия",
            "city": "Москва",
            "street": "Тверская",
            "house_number": "4321",
            "product": [
                self.product.pk,
            ],
            "where_my_money": 5412.21,
            "is_deleted": False,
        }

        response = self.client.post(reverse("retail_chain:chain_create"), data=data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        new_chain_link = ChainLink.objects.get(name="New Chain Link")
        self.assertIsNotNone(new_chain_link)
        self.assertEqual(new_chain_link.house_number, "4321")
        self.assertEqual(new_chain_link.where_my_money, 0)

    def test_update_chain_link(self):
        """Обновление звена торговой цепи."""
        data = {"name": "Updated Chain Link Name"}
        response = self.client.patch(
            reverse("retail_chain:chain_update", kwargs={"pk": self.chain_link.pk}),
            data=data,
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        updated_chain_link = ChainLink.objects.get(pk=self.chain_link.pk)
        self.assertEqual(updated_chain_link.name, "Updated Chain Link Name")

    def test_retrieve_chain_link_detail(self):
        """Детальная информация звена торговой цепи."""
        response = self.client.get(
            reverse("retail_chain:chain_info", kwargs={"pk": self.chain_link.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        serialized_data = ChainReadSerializer(instance=self.chain_link).data
        self.assertDictEqual(response.data, serialized_data)

    def test_list_chain_links(self):
        """Получение списка звеньев торговой цепи."""
        response = self.client.get(reverse("retail_chain:chain_list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        chain_links = ChainLink.objects.filter(is_deleted=False)
        serialized_data = ChainReadSerializer(chain_links, many=True).data
        self.assertListEqual(response.data["results"], serialized_data)

    def test_delete_chain_link(self):
        """Удаление звена торговой цепи."""
        response = self.client.delete(
            reverse("retail_chain:chain_delete", kwargs={"pk": self.chain_link.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        deleted_chain_link = ChainLink.objects.get(pk=self.chain_link.pk)
        self.assertTrue(deleted_chain_link.is_deleted)

    def test_restore_chain_put(self):
        """Восстановление звена торговой цепи через PUT."""
        self.chain_link.is_deleted = True
        self.chain_link.save(update_fields=["is_deleted"])

        response = self.client.put(
            reverse("retail_chain:chain_restore", kwargs={"pk": self.chain_link.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.chain_link.refresh_from_db()
        self.assertFalse(self.chain_link.is_deleted)

    def test_where_my_money_is_read_only(self):
        """Задолженность нельзя изменить через API."""
        response = self.client.patch(
            reverse("retail_chain:chain_update", kwargs={"pk": self.chain_link.pk}),
            data={"where_my_money": 999.99},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.chain_link.refresh_from_db()
        self.assertEqual(self.chain_link.where_my_money, 50)

    def test_chain_hierarchy_cycle_rejected(self):
        """Иерархия не должна содержать циклов."""
        second_link = ChainLink.objects.create(
            name="Second Link", level=self.chain_link, house_number="2"
        )

        response = self.client.patch(
            reverse("retail_chain:chain_update", kwargs={"pk": self.chain_link.pk}),
            data={"level": second_link.pk},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_filter_chain_by_city(self):
        """Фильтрация участников по городу."""
        ChainLink.objects.create(name="Moscow Link", city="Москва", house_number="1")

        response = self.client.get(reverse("retail_chain:chain_list"), {"city": "Москва"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_unauthenticated_request_returns_401(self):
        """Без токена API недоступно."""
        response = APIClient().get(reverse("retail_chain:product_list"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_non_employer_forbidden(self):
        """Пользователь без is_employer получает 403."""
        user = CustomUser.objects.create_user(
            email="user@example.com",
            password="testpassword",
            username="user",
            full_name="User",
        )
        self.client.force_authenticate(user=user)

        response = self.client.get(reverse("retail_chain:product_list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
