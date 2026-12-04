from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Product(models.Model):
    """Продукт."""

    name = models.CharField(max_length=255, verbose_name="название продукта")
    description = models.TextField(blank=True, null=True, verbose_name="описание продукта")
    preview = models.URLField(blank=True, null=True, verbose_name="просмотр продукта")
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="цена",
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Добавлен")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Изменён")

    is_deleted = models.BooleanField(default=False, verbose_name="на удаление")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Продукт"
        verbose_name_plural = "Продукты"
        ordering = ["name"]
        db_table = "product"
        constraints = [
            models.UniqueConstraint(
                fields=["name"],
                condition=Q(is_deleted=False),
                name="unique_active_product_name",
            ),
        ]


class ChainLink(models.Model):
    """Звено торговой сети."""

    name = models.CharField(max_length=150, verbose_name="название участника")
    person = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        verbose_name="представитель",
    )
    level = models.ForeignKey(
        "self",
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="levels",
        verbose_name="уровень участника",
    )

    email = models.EmailField(blank=True, null=True, verbose_name="email")
    country = models.CharField(max_length=150, blank=True, null=True, verbose_name="страна")
    city = models.CharField(max_length=150, blank=True, null=True, verbose_name="город")
    street = models.CharField(max_length=200, blank=True, null=True, verbose_name="улица")
    house_number = models.CharField(max_length=10, verbose_name="номер дома")

    product = models.ManyToManyField("Product", blank=True, verbose_name="продукт")
    where_my_money = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="задолженность",
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Добавлен")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Изменён")

    is_deleted = models.BooleanField(default=False, verbose_name="на удаление")

    def __str__(self):
        return self.name

    def clean(self):
        """Проверяет, что иерархия участников не содержит циклов."""
        super().clean()

        if self.pk and self.level_id == self.pk:
            raise ValidationError({"level": "Участник не может быть родителем самому себе."})

        seen = set()
        node = self.level
        while node is not None:
            if self.pk and node.pk == self.pk:
                raise ValidationError({"level": "Иерархия участников содержит цикл."})
            if node.pk in seen:
                raise ValidationError({"level": "Иерархия участников содержит цикл."})
            seen.add(node.pk)
            node = node.level

    class Meta:
        verbose_name = "Участник"
        verbose_name_plural = "Участники"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["city"], name="chain_link_city_index"),
        ]
        db_table = "chain_link"
        constraints = [
            models.UniqueConstraint(
                fields=["name"],
                condition=Q(is_deleted=False),
                name="unique_active_chain_link_name",
            ),
        ]
