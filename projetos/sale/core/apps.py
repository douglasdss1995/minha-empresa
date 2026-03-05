from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = 'core'

    def ready(self):
        """
        Método chamado quando a app está pronta.
        Importa os signals para registrá-los.
        """
        import core.signals
