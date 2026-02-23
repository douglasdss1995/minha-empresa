from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Max, Min, Sum

from core import models


class CustomerSalesReport:
    def __init__(self, customer: models.Customer, quantity_top: int) -> None:
        self.customer = customer
        self.quantity_top = quantity_top

    def generate_report(self) -> dict:
        # Cria a queryset base de vendas do cliente, filtrando pelo id e status ativo
        sales = models.Sale.objects.filter(customer=self.customer, active=True)

        # Verificar se cliente tem já fez uma compra, caso contrário retornar mensagem informando
        # que cliente não possui compras
        if not sales.exists():
            return {
                "customer_id": self.customer.id,
                "customer_name": self.customer.name,
                "message": "Cliente não possui compras no período informado",
            }

        # Calcular a quantidade total de compras, primeira e última compra
        sales_stats = sales.aggregate(
            total_purchases=Count("id"),
            first_purchase=Min("date"),
            last_purchase=Max("date"),
            total=Sum(
                ExpressionWrapper(
                    F("sale_items__quantity") * F("sale_items__sale_price"),
                    output_field=DecimalField(max_digits=16, decimal_places=2),
                )
            ),
        )

        # Calcular ticket médio
        # Não está sendo validado se total_purchases é maior que 0, pois já foi verificado
        # anteriormente que o cliente possui compras
        average_ticket = (
            sales_stats["total"] / sales_stats["total_purchases"]
            if sales_stats["total_purchases"] > 0
            else Decimal("0")
        )

        # Agrupar itens por produto
        top_products = (
            models.SaleItem.objects.filter(sale__in=sales)
            .values("product__id", "product__name")
            .annotate(
                purchase_count=Count("sale"),
                total_spent=Sum(
                    ExpressionWrapper(
                        F("quantity") * F("sale_price"),
                        output_field=DecimalField(max_digits=16, decimal_places=2),
                    )
                ),
            )
            .order_by("-total_spent")[: self.quantity_top]
        )

        # Formatar dados dos top produtos
        top_products_data = [
            {
                "product_id": item["product__id"],
                "product_name": item["product__name"],
                # Total gasto com o produto
                "total_spent": item["total_spent"],
                # Total de vezes que o produto foi comprado
                "purchase_count": item["purchase_count"],
            }
            for item in top_products
        ]

        # Monta resposta com os dados do relatório
        return {
            "customer_id": self.customer.id,
            "customer_name": self.customer.name,
            "customer_income": self.customer.income,
            "total_purchases": sales_stats["total_purchases"],
            "total_spent": sales_stats["total"],
            "average_ticket": average_ticket,
            "first_purchase_date": sales_stats["first_purchase"],
            "last_purchase_date": sales_stats["last_purchase"],
            "top_products": top_products_data,
        }
