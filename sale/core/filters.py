import django_filters

from core import models


class ProductFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    product_group = django_filters.CharFilter(
        field_name="product_group__name", lookup_expr="icontains"
    )
    supplier = django_filters.CharFilter(
        field_name="supplier__name", lookup_expr="icontains"
    )

    class Meta:
        model = models.Product
        fields = [
            "name",
            "product_group",
            "supplier",
        ]


class CustomerFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    district = django_filters.CharFilter(
        field_name="district__name", lookup_expr="icontains"
    )
    city = django_filters.CharFilter(
        field_name="district__city__name", lookup_expr="icontains"
    )
    state = django_filters.CharFilter(
        field_name="district__city__state__name", lookup_expr="icontains"
    )

    class Meta:
        model = models.Customer
        fields = ["name", "district", "city", "state"]
