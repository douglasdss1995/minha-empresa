from rest_framework import serializers


class ExampleSerializer(serializers.Serializer):
    # Texto
    name = serializers.CharField(max_length=100)
    description = serializers.CharField(max_length=500, required=False)

    # Numéricos
    legal_document = serializers.IntegerField(min_value=0, max_value=150)
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    rating = serializers.FloatField(min_value=0, max_value=5)

    # Booleanos
    is_active = serializers.BooleanField(default=True)

    # Read Only / Somente Leitura
    age = serializers.ReadOnlyField()

    # Datas
    birth_date = serializers.DateField()
    created_at = serializers.DateTimeField()
    start_time = serializers.TimeField()

    # Email e URL
    email = serializers.EmailField()
    website = serializers.URLField()

    # Arquivo
    image = serializers.ImageField()
    document = serializers.FileField()

    # JSON
    metadata = serializers.JSONField()

    # UUID
    uuid = serializers.UUIDField()
