from django.db import models


class BaseModel(models.Model):
    id = models.BigAutoField(
        db_column="id", primary_key=True, editable=False, null=False
    )
    criado_em = models.DateTimeField(auto_now_add=True, editable=False, null=False)
    modificado_em = models.DateTimeField(auto_now=True, editable=False, null=False)
    is_ativo = models.BooleanField(default=True, null=False)


class Funcionario(BaseModel):
    departamento = models.ForeignKey(
        to="Departamento", on_delete=models.RESTRICT, null=False
    )
    salario = models.DecimalField(max_digits=10, decimal_places=2, null=False)
    nome = models.CharField(max_length=100)
    departamento = models.ForeignKey(
        "Departamento", on_delete=models.RESTRICT, null=False
    )
    salario = models.DecimalField(max_digits=10, max_length=2, null=True)

    class Meta:
        # Nome da tabela no banco
        db_table = "funcionario"

        # Ordenação padrão (queries)
        ordering = ["-criado_em"]  # mais recente primeiro

        # Nome singular/plural no admin
        verbose_name = "Funcionario"
        verbose_name_plural = "Funcionarios"

        # Índices para performance
        indexes = [
            models.Index(fields=["nome"]),
            models.Index(fields=["salario", "-criado_em"]),
        ]

        # Ou constraints (mais moderno)
        constraints = [
            models.UniqueConstraint(
                fields=["nome", "departamento"],
                name="unique_nome_departamento",
            ),
        ]

        # Gerenciado pelo Django ou não
        managed = True

    def __str__(self):
        return self.nome


class Departamento(BaseModel):
    descricao = models.CharField(max_length=100)

    class Meta:
        managed = True


class Vendedor(BaseModel):
    nome = models.CharField(max_length=100)

    class Meta:
        managed = True


class Produto(BaseModel):
    descricao = models.CharField(max_length=100)

    class Meta:
        managed = True


class Venda(BaseModel):
    vendedor = models.ForeignKey("Vendedor", on_delete=models.RESTRICT, null=False)

    class Meta:
        managed = True


class VendaItem(BaseModel):
    venda = models.ForeignKey("Venda", on_delete=models.RESTRICT, null=False)
    produto = models.ForeignKey("Produto", on_delete=models.RESTRICT, null=False)
    quantidade = models.DecimalField(max_digits=10, decimal_places=2)
    valor_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        managed = True
