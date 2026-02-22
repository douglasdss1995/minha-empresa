from core.models import Branch, Product

# SEM select_related - N+1 queries
products = Product.objects.all()  # 1 query

for product in products:  # 1000 produtos
    print(f"{product.name} - {product.product_group.name}")  # +1 query por produto
    print(f"Fornecedor: {product.supplier.name}")  # +1 query por produto
# Total: 2001 queries! 😱

# COM select_related - 1 query
products = Product.objects.select_related(
    "product_group", "supplier"
).all()  # 1 query com JOINs

for product in products:
    print(f"{product.name} - {product.product_group.name}")  # Sem query extra
    print(f"Fornecedor: {product.supplier.name}")  # Sem query extra
# Total: 1 query! 🎉

# SQL Gerado:
# SELECT product.*, product_group.*, supplier.*
# FROM product
# INNER JOIN product_group ON product.id_product_group = product_group.id
# INNER JOIN supplier ON product.id_supplier = supplier.id


# Filial → Vendas (ForeignKey reverse)

# ❌ SEM prefetch_related - N+1 queries
branches = Branch.objects.all()  # 1 query

for branch in branches:  # 50 filiais
    sales = branch.sales.all()  # +1 query por filial = 50 queries
    print(f"{branch.name}: {sales.count()} vendas")
# Total: 51 queries

# ✅ COM prefetch_related - 2 queries
branches = Branch.objects.prefetch_related("sales")  # 2 queries

for branch in branches:
    sales = branch.sales.all()  # Cached! Sem query
    print(f"{branch.name}: {sales.count()} vendas")
# Total: 2 queries

# Como funciona:
# Query 1: SELECT * FROM branch
# Query 2: SELECT * FROM sale WHERE id_branch IN (1, 2, 3, ..., 50)
# Django faz o match em Python
