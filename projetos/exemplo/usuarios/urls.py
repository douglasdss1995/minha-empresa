from rest_framework import routers

from usuarios import viewsets

router = routers.DefaultRouter()
router.register('funcionario', viewsets.FuncionarioViewSet)

urlpatterns = router.urls
