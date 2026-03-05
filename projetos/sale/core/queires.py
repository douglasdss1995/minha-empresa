from .models import Product

# ❌ ISSO NÃO EXECUTA A QUERY!
products = Product.objects.all()

# ✅ ISSO EXECUTA A QUERY (ao iterar)
for product in products:
    print(product.name)

# ✅ ISSO TAMBÉM EXECUTA (ao converter para lista)
product_list = list(products)

# ✅ ISSO TAMBÉM EXECUTA (ao contar)
total = products.count()


# Todas estas operações NÃO executam queries ainda
products = Product.objects.all()
products = products.filter(is_active=True)
products = products.filter(price__gte=100)
products = products.order_by('name')

# APENAS AQUI a query é executada (UMA ÚNICA VEZ)
for product in products:
    print(product.name)


# Django ORM
products = Product.objects.filter(price__gte=100, is_active=True)

# SQL gerado (aproximadamente)
"""
SELECT * FROM product
WHERE price >= 100
AND is_active = true;
"""


# O método Retorna todos os registros de Product
products = Product.objects.all()

# A query é executada aqui
# O loop for passa por todos os produtos
for product in products:
    print(product.name)
