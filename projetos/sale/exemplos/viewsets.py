from rest_framework.decorators import action
from rest_framework.response import Response

from core import models, serializers, viewsets


class CityViewSet(viewsets.BaseViewSet):
    """ViewSet for City model."""

    queryset = models.City.objects.select_related("state").all()
    serializer_class = serializers.CitySerializer
    filterset_fields = ["name", "state", "active"]
    search_fields = ["name", "state__name"]
    ordering_fields = ["id", "name", "state__name"]
    ordering = ["name"]

    @action(detail=False, methods=["get"])
    def custom_list_action(self, request):
        """Action que opera em uma lista."""
        return Response(
            {"message": "Esta é uma ação personalizada para a lista de cidades."}
        )

    @action(detail=True, methods=["post"])
    def custom_detail_action(self, request, pk=None):
        """Action que opera em um objeto específico."""
        return Response(
            {
                "message": f"Esta é uma ação personalizada para o objeto de cidade com pk={pk}."
            }
        )
