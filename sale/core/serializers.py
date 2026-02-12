from rest_framework import serializers

from .models import (
    Branch,
    City,
    Customer,
    Department,
    District,
    Employee,
    MaritalStatus,
    Product,
    ProductGroup,
    Sale,
    SaleItem,
    State,
    Supplier,
    Zone,
)


class BaseSerializer(serializers.ModelSerializer):
    """Base serializer with common fields."""

    class Meta:
        fields = ['id', 'created_at', 'modified_at', 'active']
        read_only_fields = ['id', 'created_at', 'modified_at']


class DimensionSerializer(BaseSerializer):
    """Base serializer for dimension models."""

    class Meta(BaseSerializer.Meta):
        fields = BaseSerializer.Meta.fields + ['name']


# Serializers simples (apenas leitura de nome)
class StateListSerializer(serializers.ModelSerializer):
    """Serializer for State in list views."""

    class Meta:
        model = State
        fields = ['id', 'name', 'abbreviation']


class CityListSerializer(serializers.ModelSerializer):
    """Serializer for City in list views."""

    state_name = serializers.CharField(source='state.name', read_only=True)

    class Meta:
        model = City
        fields = ['id', 'name', 'state_name']


class ZoneListSerializer(serializers.ModelSerializer):
    """Serializer for Zone in list views."""

    class Meta:
        model = Zone
        fields = ['id', 'name']


class DistrictListSerializer(serializers.ModelSerializer):
    """Serializer for District in list views."""

    city_name = serializers.CharField(source='city.name', read_only=True)
    zone_name = serializers.CharField(source='zone.name', read_only=True)

    class Meta:
        model = District
        fields = ['id', 'name', 'city_name', 'zone_name']


class DepartmentListSerializer(serializers.ModelSerializer):
    """Serializer for Department in list views."""

    class Meta:
        model = Department
        fields = ['id', 'name']


class MaritalStatusListSerializer(serializers.ModelSerializer):
    """Serializer for MaritalStatus in list views."""

    class Meta:
        model = MaritalStatus
        fields = ['id', 'name']


class ProductGroupListSerializer(serializers.ModelSerializer):
    """Serializer for ProductGroup in list views."""

    class Meta:
        model = ProductGroup
        fields = ['id', 'name', 'commission_percentage', 'gain_percentage']


class SupplierListSerializer(serializers.ModelSerializer):
    """Serializer for Supplier in list views."""

    class Meta:
        model = Supplier
        fields = ['id', 'name', 'legal_document']


# Serializers completos
class StateSerializer(DimensionSerializer):
    """Serializer for State model."""

    class Meta(DimensionSerializer.Meta):
        model = State
        fields = DimensionSerializer.Meta.fields + ['abbreviation']


class ZoneSerializer(DimensionSerializer):
    """Serializer for Zone model."""

    class Meta(DimensionSerializer.Meta):
        model = Zone


class CitySerializer(DimensionSerializer):
    """Serializer for City model."""

    state_name = serializers.CharField(source='state.name', read_only=True)
    state_abbreviation = serializers.CharField(source='state.abbreviation', read_only=True)

    class Meta(DimensionSerializer.Meta):
        model = City
        fields = DimensionSerializer.Meta.fields + [
            'state',
            'state_name',
            'state_abbreviation',
        ]


class DistrictSerializer(DimensionSerializer):
    """Serializer for District model."""

    city_name = serializers.CharField(source='city.name', read_only=True)
    zone_name = serializers.CharField(source='zone.name', read_only=True)

    class Meta(DimensionSerializer.Meta):
        model = District
        fields = DimensionSerializer.Meta.fields + [
            'city',
            'city_name',
            'zone',
            'zone_name',
        ]


class BranchSerializer(DimensionSerializer):
    """Serializer for Branch model."""

    district_name = serializers.CharField(source='district.name', read_only=True)
    city_name = serializers.CharField(source='district.city.name', read_only=True)

    class Meta(DimensionSerializer.Meta):
        model = Branch
        fields = DimensionSerializer.Meta.fields + [
            'district',
            'district_name',
            'city_name',
        ]


class DepartmentSerializer(DimensionSerializer):
    """Serializer for Department model."""

    class Meta(DimensionSerializer.Meta):
        model = Department


class MaritalStatusSerializer(DimensionSerializer):
    """Serializer for MaritalStatus model."""

    class Meta(DimensionSerializer.Meta):
        model = MaritalStatus


class CustomerSerializer(DimensionSerializer):
    """Serializer for Customer model."""

    gender_display = serializers.CharField(source='get_gender_display', read_only=True)
    district_name = serializers.CharField(source='district.name', read_only=True)
    marital_status_name = serializers.CharField(source='marital_status.name', read_only=True)

    class Meta(DimensionSerializer.Meta):
        model = Customer
        fields = DimensionSerializer.Meta.fields + [
            'gender',
            'gender_display',
            'income',
            'district',
            'district_name',
            'marital_status',
            'marital_status_name',
        ]


class EmployeeSerializer(DimensionSerializer):
    """Serializer for Employee model."""

    age = serializers.IntegerField(read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)
    district_name = serializers.CharField(source='district.name', read_only=True)
    marital_status_name = serializers.CharField(source='marital_status.name', read_only=True)

    class Meta(DimensionSerializer.Meta):
        model = Employee
        fields = DimensionSerializer.Meta.fields + [
            'salary',
            'gender',
            'admission_date',
            'birth_date',
            'age',
            'department',
            'department_name',
            'district',
            'district_name',
            'marital_status',
            'marital_status_name',
        ]


class ProductGroupSerializer(DimensionSerializer):
    """Serializer for ProductGroup model."""

    class Meta(DimensionSerializer.Meta):
        model = ProductGroup
        fields = DimensionSerializer.Meta.fields + [
            'commission_percentage',
            'gain_percentage',
        ]


class SupplierSerializer(DimensionSerializer):
    """Serializer for Supplier model."""

    class Meta(DimensionSerializer.Meta):
        model = Supplier
        fields = DimensionSerializer.Meta.fields + ['legal_document']


class ProductSerializer(DimensionSerializer):
    """Serializer for Product model."""

    product_group_name = serializers.CharField(source='product_group.name', read_only=True)
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)

    class Meta(DimensionSerializer.Meta):
        model = Product
        fields = DimensionSerializer.Meta.fields + [
            'cost_price',
            'sale_price',
            'product_group',
            'product_group_name',
            'supplier',
            'supplier_name',
        ]


class SaleItemSerializer(BaseSerializer):
    """Serializer for SaleItem model."""

    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta(BaseSerializer.Meta):
        model = SaleItem
        fields = BaseSerializer.Meta.fields + [
            'quantity',
            'product',
            'product_name',
            'sale',
            'sale_price',
        ]


class SaleItemCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating SaleItem (without sale_id)."""

    class Meta:
        model = SaleItem
        fields = ['product', 'quantity', 'sale_price']


class SaleSerializer(BaseSerializer):
    """Serializer for Sale model."""

    branch_name = serializers.CharField(source='branch.name', read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    employee_name = serializers.CharField(source='employee.name', read_only=True)
    items = SaleItemSerializer(source='saleitem_set', many=True, read_only=True)

    class Meta(BaseSerializer.Meta):
        model = Sale
        fields = BaseSerializer.Meta.fields + [
            'date',
            'branch',
            'branch_name',
            'customer',
            'customer_name',
            'employee',
            'employee_name',
            'items',
        ]


class SaleCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating Sale with items."""

    items = SaleItemCreateSerializer(many=True, write_only=True)

    class Meta:
        model = Sale
        fields = ['date', 'branch', 'customer', 'employee', 'items', 'active']

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        sale = Sale.objects.create(**validated_data)

        for item_data in items_data:
            SaleItem.objects.create(sale=sale, **item_data)

        return sale
