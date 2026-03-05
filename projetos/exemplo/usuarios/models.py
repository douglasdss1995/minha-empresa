from django.db import models


class ModeloBase(models.Model):
    id = models.AutoField(primary_key=True, null=False, blank=False)
    ativo = models.BooleanField(null=False, blank=False, default=True)

    class Meta:
        abstract = True


class Funcionario(ModeloBase):
    nome = models.CharField(max_length=255, null=False, blank=False)
    salario = models.DecimalField(null=False, blank=False, max_digits=10, decimal_places=2)
    departamento = models.ForeignKey(
        to='Departamento',
        on_delete=models.RESTRICT,
        null=True
    )

    def __str__(self):
        return self.nome


class Departamento(ModeloBase):
    descricao = models.CharField(max_length=255, null=False, blank=False)

    def __str__(self):
        return self.descricao


class Teste(ModeloBase):
    descricao = models.CharField(max_length=255, null=False, blank=False)

    def __str__(self):
        return self.descricao
