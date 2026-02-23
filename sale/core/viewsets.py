from django.db.models import Count
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core import filters, models, request_serializers, selectors, serializers, services


class BaseViewSet(viewsets.ModelViewSet):
    """Base ViewSet with common configurations."""

    def get_queryset(self):
        """Override to allow filtering by active status."""
        queryset = super().get_queryset()
        active = self.request.query_params.get("active", None)

        if active is not None:
            active_bool = active.lower() in ["true", "1", "yes"]
            queryset = queryset.filter(active=active_bool)

        return queryset


class StateViewSet(BaseViewSet):
    """ViewSet for State model."""

    queryset = models.State.objects.all()
    serializer_class = serializers.StateSerializer
    filterset_fields = ["name", "abbreviation", "active"]
    search_fields = ["name", "abbreviation"]
    ordering_fields = ["id", "name", "abbreviation"]
    ordering = ["name"]


class ZoneViewSet(BaseViewSet):
    """ViewSet for Zone model."""

    queryset = models.Zone.objects.all()
    serializer_class = serializers.ZoneSerializer
    filterset_fields = ["name", "active"]
    search_fields = ["name"]
    ordering_fields = ["id", "name"]
    ordering = ["name"]


class CityViewSet(BaseViewSet):
    """ViewSet for City model."""

    queryset = models.City.objects.select_related("state").all()
    serializer_class = serializers.CitySerializer
    filterset_fields = ["name", "state", "active"]
    search_fields = ["name", "state__name"]
    ordering_fields = ["id", "name", "state__name"]
    ordering = ["name"]


class DistrictViewSet(BaseViewSet):
    """ViewSet for District model."""

    queryset = models.District.objects.select_related("city", "zone").all()
    serializer_class = serializers.DistrictSerializer
    filterset_fields = ["name", "city", "zone", "active"]
    search_fields = ["name", "city__name", "zone__name"]
    ordering_fields = ["id", "name"]
    ordering = ["name"]


class BranchViewSet(BaseViewSet):
    """ViewSet for Branch model."""

    queryset = models.Branch.objects.select_related("district", "district__city").all()
    serializer_class = serializers.BranchSerializer
    filterset_fields = ["name", "district", "active"]
    search_fields = ["name", "district__name"]
    ordering_fields = ["id", "name"]
    ordering = ["name"]


class DepartmentViewSet(BaseViewSet):
    """ViewSet for Department model."""

    queryset = models.Department.objects.all()
    serializer_class = serializers.DepartmentSerializer
    filterset_fields = ["name", "active"]
    search_fields = ["name"]
    ordering_fields = ["id", "name"]
    ordering = ["name"]

    @action(detail=False, methods=["get"])
    def report_employees_quantity(
        self,
        request,
        *args,
        **kwargs,
    ):
        """Get the number of employees in each department."""
        # Busca todos os departamentos, utilizando prefetch_related para otimizar a consulta
        # dos funcionários relacionados
        departments = (
            models.Department.objects.prefetch_related("employees")
            .values("id", "name")
            .annotate(employees_quantity=Count("employees"))
        )
        return Response(list(departments))


class MaritalStatusViewSet(BaseViewSet):
    """ViewSet for MaritalStatus model."""

    queryset = models.MaritalStatus.objects.all()
    serializer_class = serializers.MaritalStatusSerializer
    filterset_fields = ["name", "active"]
    search_fields = ["name"]
    ordering_fields = ["id", "name"]
    ordering = ["name"]


class CustomerViewSet(BaseViewSet):
    """ViewSet for Customer model."""

    queryset = models.Customer.objects.select_related(
        "district", "marital_status"
    ).all()
    serializer_class = serializers.CustomerSerializer
    filterset_fields = [
        "name",
        "gender",
        "district",
        "marital_status",
        "active",
    ]
    search_fields = ["name"]
    ordering_fields = ["id", "name", "income"]
    ordering = ["name"]

    @action(detail=True, methods=["get"])
    def sales_report(self, request, pk=None):
        """
        Criar um endpoint que retorne um relatório detalhado de vendas para um cliente específico,
        incluindo:
            Quantidade total de compras
            Valor total gasto
            Ticket médio
            Produtos N produtos mais comprados
            Sendo N um parâmetro recebido via API

        GET /api/customers/{id}/sales_report/

        Retorna:
        - Informações do cliente
        - Total de compras
        - Valor total gasto
        - Ticket médio
        - Primeira e última compra
        - Top 10 produtos mais comprados
        """
        # Busca o cliente enviado no URL
        customer = self.get_object()
        # Valida o parâmetro quantity_top recebido via query params, com valor default de 10
        request_serializer = request_serializers.CustomerSalesReportSerializer(
            data=request.query_params
        )
        # Valida os dados recebidos, levantando exceção caso sejam inválidos
        request_serializer.is_valid(raise_exception=True)
        # Obtém o valor de quantity_top, ou usa o valor default definido no serializer caso
        # não seja enviado
        quantity_top = request_serializer.validated_data.get("quantity_top", 10)

        # Gera o relatório de vendas do cliente utilizando a classe de serviço
        customer_sales_report = services.CustomerSalesReport(
            customer=customer, quantity_top=quantity_top
        )
        # Gera o relatório de vendas do cliente, retornando um dicionário com os dados formatados
        report_data = customer_sales_report.generate_report()

        # Serializar e retornar
        serializer = request_serializers.SaleReportSerializer(report_data)
        return Response(serializer.data, status=status.HTTP_200_OK)


class EmployeeViewSet(BaseViewSet):
    """ViewSet for Employee model."""

    queryset = models.Employee.objects.select_related(
        "department", "district", "marital_status"
    ).all()
    serializer_class = serializers.EmployeeSerializer
    filterset_fields = [
        "name",
        "gender",
        "department",
        "district",
        "marital_status",
        "active",
    ]
    search_fields = ["name"]
    ordering_fields = ["id", "name", "salary", "admission_date"]
    ordering = ["name"]

    @action(detail=False, methods=["get"])
    def by_department(self, request):
        """List employees grouped by department."""
        department_id = request.query_params.get("department_id")

        if not department_id:
            return Response({"error": "department_id is required"}, status=400)

        employees = self.get_queryset().filter(department_id=department_id)
        serializer = self.get_serializer(employees, many=True)
        return Response(serializer.data)


class ProductGroupViewSet(BaseViewSet):
    """ViewSet for ProductGroup model."""

    queryset = models.ProductGroup.objects.all()
    serializer_class = serializers.ProductGroupSerializer
    filterset_fields = ["name", "active"]
    search_fields = ["name"]
    ordering_fields = ["id", "name", "commission_percentage", "gain_percentage"]
    ordering = ["name"]


class SupplierViewSet(BaseViewSet):
    """ViewSet for Supplier model."""

    queryset = models.Supplier.objects.all()
    serializer_class = serializers.SupplierSerializer
    filterset_fields = ["name", "legal_document", "active"]
    search_fields = ["name", "legal_document"]
    ordering_fields = ["id", "name"]
    ordering = ["name"]


class ProductViewSet(BaseViewSet):
    """ViewSet for Product model."""

    queryset = models.Product.objects.all()
    serializer_class = serializers.ProductSerializer
    filterset_class = filters.ProductFilter

    filterset_fields = [
        "name",
        "product_group",
        "supplier",
        "active",
    ]
    search_fields = ["name", "product_group__name", "supplier__name"]
    ordering_fields = ["id", "name", "cost_price", "sale_price"]
    ordering = ["name"]

    @action(detail=False, methods=["get"])
    def get_all_products(self, request):
        """Custom action to get all products with their groups and suppliers."""
        products = selectors.get_all_products()
        serializer = self.get_serializer(products, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def get_paginated_products(self, request):
        """Custom method to get paginated products with their groups and suppliers."""
        products = selectors.get_all_products()
        page = self.paginate_queryset(products)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(products, many=True)
        return Response(serializer.data)


class SaleViewSet(BaseViewSet):
    """ViewSet for Sale model."""

    queryset = models.Sale.objects.select_related(
        "branch", "customer", "employee"
    ).prefetch_related("saleitem_set__product")

    filterset_fields = [
        "date",
        "branch",
        "customer",
        "employee",
        "active",
    ]
    search_fields = ["customer__name", "employee__name"]
    ordering_fields = ["id", "date"]
    ordering = ["-date"]

    def get_serializer_class(self):
        """Use different serializers for create and other actions."""
        if self.action == "create":
            return serializers.SaleCreateSerializer
        return serializers.SaleSerializer


class SaleItemViewSet(BaseViewSet):
    """ViewSet for SaleItem model."""

    queryset = models.SaleItem.objects.select_related("product", "sale").all()
    serializer_class = serializers.SaleItemSerializer
    filterset_fields = ["sale", "product", "active"]
    search_fields = ["product__name"]
    ordering_fields = ["id", "quantity"]
    ordering = ["id"]
