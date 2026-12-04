from rest_framework import serializers

from retail_chain.models import ChainLink, Product


class ProductSerializer(serializers.ModelSerializer):
    """Сериализатор продукта."""

    class Meta:
        model = Product
        fields = [
            "name",
            "description",
            "preview",
            "price",
            "created_at",
            "updated_at",
            "is_deleted",
        ]
        read_only_fields = ["created_at", "updated_at", "is_deleted"]

    def validate_name(self, value):
        queryset = Product.objects.filter(name=value, is_deleted=False)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("Продукт с таким названием уже существует.")
        return value


class ChainSerializer(serializers.ModelSerializer):
    """Сериализатор для записи звена торговой цепи."""

    product = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Product.objects.filter(is_deleted=False),
        required=False,
    )

    class Meta:
        model = ChainLink
        fields = [
            "name",
            "person",
            "level",
            "email",
            "country",
            "city",
            "street",
            "house_number",
            "product",
            "where_my_money",
            "created_at",
            "updated_at",
            "is_deleted",
        ]
        read_only_fields = ["where_my_money", "created_at", "updated_at", "is_deleted"]

    def validate_name(self, value):
        queryset = ChainLink.objects.filter(name=value, is_deleted=False)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("Участник с таким названием уже существует.")
        return value

    def validate(self, attrs):
        """Запрещает делать участника родителем самого себя и создавать циклы."""
        level = attrs.get("level", self.instance.level if self.instance else None)
        current_pk = self.instance.pk if self.instance else None

        seen = set()
        node = level
        while node is not None:
            if current_pk is not None and node.pk == current_pk:
                raise serializers.ValidationError(
                    {"level": "Участник не может быть родителем самому себе."}
                )
            if node.pk in seen:
                raise serializers.ValidationError(
                    {"level": "Иерархия участников содержит цикл."}
                )
            seen.add(node.pk)
            node = node.level

        return attrs


class ChainReadSerializer(serializers.ModelSerializer):
    """Сериализатор для чтения звена торговой цепи."""

    product = serializers.SerializerMethodField()

    class Meta:
        model = ChainLink
        fields = [
            "name",
            "person",
            "level",
            "email",
            "country",
            "city",
            "street",
            "house_number",
            "product",
            "where_my_money",
            "created_at",
            "updated_at",
            "is_deleted",
        ]

    def get_product(self, obj):
        """Возвращает только активные продукты, привязанные к участнику."""
        products = [product for product in obj.product.all() if not product.is_deleted]
        return ProductSerializer(products, many=True).data
