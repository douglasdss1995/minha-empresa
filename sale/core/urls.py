from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .viewsets import (
    BranchViewSet,
    CityViewSet,
    CustomerViewSet,
    DepartmentViewSet,
    DistrictViewSet,
    EmployeeViewSet,
    MaritalStatusViewSet,
    ProductGroupViewSet,
    ProductViewSet,
    SaleItemViewSet,
    SaleViewSet,
    StateViewSet,
    SupplierViewSet,
    ZoneViewSet,
)

router = DefaultRouter()

# Dimensões geográficas
router.register('state', StateViewSet, basename='state')
router.register('zone', ZoneViewSet, basename='zone')
router.register('city', CityViewSet, basename='city')
router.register('district', DistrictViewSet, basename='district')
router.register('branch', BranchViewSet, basename='branch')

# Dimensões organizacionais
router.register('department', DepartmentViewSet, basename='department')
router.register('marital_status', MaritalStatusViewSet, basename='maritalstatus')

# Dimensões de pessoas
router.register('customer', CustomerViewSet, basename='customer')
router.register('employee', EmployeeViewSet, basename='employee')

# Dimensões de produtos
router.register('product_group', ProductGroupViewSet, basename='productgroup')
router.register('supplier', SupplierViewSet, basename='supplier')
router.register('product', ProductViewSet, basename='product')

# Fatos (vendas)
router.register('sale', SaleViewSet, basename='sale')
router.register('sale_item', SaleItemViewSet, basename='saleitem')

urlpatterns = [
    path('', include(router.urls)),
]
