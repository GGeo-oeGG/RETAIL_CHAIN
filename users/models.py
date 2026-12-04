from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    """Пользователь с авторизацией по email."""

    # Вместо пары first_name/last_name используется одно поле full_name.
    first_name = None
    last_name = None

    full_name = models.CharField(max_length=150, verbose_name="полное имя")
    email = models.EmailField(unique=True, verbose_name="ваш Email")
    phone_number = models.CharField(max_length=32, null=True, blank=True, verbose_name="телефон")
    is_employer = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="добавлен")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="изменён")
    is_deleted = models.BooleanField(default=False, verbose_name="на удаление")

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = [
        "username",
        "full_name",
    ]

    def __str__(self):
        return self.email

    def get_full_name(self):
        return self.full_name

    def get_short_name(self):
        return self.full_name

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ["email"]
        db_table = "custom_user"
