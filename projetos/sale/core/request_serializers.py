# serializers.py
from rest_framework import serializers


class CustomerSalesReportSerializer(serializers.Serializer):
    """Serializer para relatório de vendas do cliente."""

    quantity_top = serializers.IntegerField(min_value=1, default=5, required=False)


class ProductSalesSerializer(serializers.Serializer):
    """Serializer para produtos mais comprados."""

    product_id = serializers.IntegerField()
    product_name = serializers.CharField()
    total_spent = serializers.DecimalField(max_digits=16, decimal_places=2)
    purchase_count = serializers.IntegerField()


class SaleReportSerializer(serializers.Serializer):
    """Serializer para relatório de vendas do cliente."""

    customer_id = serializers.IntegerField()
    customer_name = serializers.CharField()
    customer_income = serializers.DecimalField(max_digits=16, decimal_places=2)
    total_purchases = serializers.IntegerField()
    total_spent = serializers.DecimalField(max_digits=16, decimal_places=2)
    average_ticket = serializers.DecimalField(max_digits=16, decimal_places=2)
    first_purchase_date = serializers.DateTimeField()
    last_purchase_date = serializers.DateTimeField()
    top_products = ProductSalesSerializer(many=True)
