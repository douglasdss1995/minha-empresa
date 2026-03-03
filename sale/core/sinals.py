from django.db.models.signals import post_save
from django.dispatch import receiver

from core import helpers

from .models import Product


@receiver(post_save, sender=Product)
def post_save_product(sender, instance, created, **kwargs):
    """Signal executado após salvar um produto."""
    if created:
        helpers.send_email(
            subject='Novo produto criado',
            message=f'Produto criado: {instance.name}',
            recipient_list=['admin@example.com'],
        )
    else:
        helpers.send_email(
            subject='Produto atualizado',
            message=f'Produto atualizado: {instance.name}',
            recipient_list=['admin@example.com'],
        )
