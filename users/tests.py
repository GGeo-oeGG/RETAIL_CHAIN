from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from users.models import CustomUser


class TestUsers(APITestCase):
    """Тесты пользователей."""

    def setUp(self):
        self.client = APIClient()
        self.admin_user = CustomUser.objects.create_superuser(
            email="admin@example.com", password="password", username="admin"
        )
        self.client.force_authenticate(user=self.admin_user)

    def test_create_custom_user(self):
        """Создание пользователя."""
        data = {
            "username": "testuser",
            "email": "newuser@example.com",
            "full_name": "New User",
            "phone_number": "+79876543210",
            "is_employer": True,
            "password": "password",
        }
        response = self.client.post(reverse("users:create_user"), data=data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        new_user = CustomUser.objects.get(email="newuser@example.com")
        self.assertTrue(new_user.check_password("password"))
        self.assertFalse(new_user.is_employer)

    def test_update_custom_user(self):
        """Обновление пользователя."""
        user_data = {"email": "update@example.com"}
        response = self.client.patch(
            reverse("users:update_user", kwargs={"pk": self.admin_user.pk}), data=user_data
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        updated_user = CustomUser.objects.get(pk=self.admin_user.pk)
        self.assertEqual(updated_user.email, "update@example.com")

    def test_update_password_is_hashed(self):
        """Новый пароль сохраняется в виде хеша, а не открытым текстом."""
        response = self.client.patch(
            reverse("users:update_user", kwargs={"pk": self.admin_user.pk}),
            data={"password": "newpassword123"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        updated_user = CustomUser.objects.get(pk=self.admin_user.pk)
        self.assertNotEqual(updated_user.password, "newpassword123")
        self.assertTrue(updated_user.check_password("newpassword123"))

    def test_retrieve_custom_user_detail(self):
        """Детальная информация о пользователе."""
        response = self.client.get(
            reverse("users:info_user", kwargs={"pk": self.admin_user.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], self.admin_user.email)

    def test_delete_custom_user(self):
        """Удаление пользователя переводит запись в soft delete."""
        response = self.client.delete(
            reverse("users:delete_user", kwargs={"pk": self.admin_user.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        deleted_user = CustomUser.objects.get(pk=self.admin_user.pk)
        self.assertTrue(deleted_user.is_deleted)
        self.assertFalse(deleted_user.is_active)
