"""
=============================================================================
EXERCÍCIOS: QuerySets e Lookup Expressions no Django
=============================================================================
Pratique os conceitos aprendidos na aula de QuerySets.
Cada exercício tem um enunciado explicando o problema e uma função
com a resolução comentada.

Tente resolver cada exercício ANTES de olhar a resolução!
Dica: comente a resolução e tente implementar sozinho.

Modelos disponíveis (resumo dos campos principais):
- Product: name, cost_price, sale_price, active, id_product_group, id_supplier
- Employee: name, salary, gender, admission_date, birth_date, active, id_department
- Customer: name, gender, income, active, id_district, id_marital_status
- Department: name, active
- ProductGroup: name, commission_percentage, gain_percentage, active
- Sale: date, active, id_branch, id_customer, id_employee
- SaleItem: quantity, sale_price (nullable), active, id_product, id_sale
- State: name, abbreviation, active
- Supplier: name, legal_document, active
- District: name, active, id_city, id_zone
- City: name, active, id_state
- Zone: name, active
=============================================================================
"""

from django.db.models import Avg, Count, Max, Min, Sum

from core.models import Department, Employee, ProductGroup


# =============================================================================
# Exercício 1
# =============================================================================
# Contar quantos produtos existem em cada grupo de produtos.
# Liste todos os grupos de produtos ativos, mostrando o nome do grupo e quantos
# produtos cada um possui.
# Imprima o nome do grupo de produtos e a quantidade de produtos
def exercicio_01() -> None:
    result = (
        ProductGroup.objects.filter(active=True)
        .annotate(total_produtos=Count("product"))
        .order_by("-total_produtos")
    )

    for item in result:
        print(f"Grupo: {item.name} - Quantidade: {item.total_produtos}")


# =============================================================================
# Exercício 2
# =============================================================================
# Liste os nomes de todos os departamentos ativos e quantidade de funcionários.
# Ordene do departamento com mais funcionários para o com menos.
# Imprima o nome do departamento e quantidade
def exercicio_02() -> None:
    result = (
        Department.objects.filter(active=True)
        .annotate(total_funcionarios=Count("employee"))
        .order_by("-total_funcionarios")
    )

    for item in result:
        print(f"Departamento: {item.name} - Quantidade: {item.total_funcionarios}")


# =============================================================================
# Exercício 3
# =============================================================================
# Para um departamento específico (recebido por parâmetro), calcule:
# - total: soma de todos os salários
# - media: média dos salários
# - menor: menor salário
# - maior: maior salário
# - quantidade: total de funcionários
# Considere APENAS funcionários ativos.
# Imprima o nome do departamento e os valores calculados
def get_department_salary_stats(department_id: int) -> dict:
    department = Department.objects.get(id=department_id)
    print(f"Departamento: {department.name}")
    return Employee.objects.filter(
        department=department_id,
        active=True,
    ).aggregate(
        total=Sum("salary"),
        media=Avg("salary"),
        menor=Min("salary"),
        maior=Max("salary"),
        quantidade=Count("id"),
    )
