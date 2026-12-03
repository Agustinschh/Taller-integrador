from rest_framework import viewsets, permissions
from .models import Reseña
from .serializers import ReseñaSerializer, compro_producto
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

class ReseñaViewSet(viewsets.ModelViewSet):
    queryset = Reseña.objects.all()
    serializer_class = ReseñaSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['producto']
    pagination_class = None

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy', 'puede_comentar']:
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    @action(detail=False, methods=['get'])
    def puede_comentar(self, request):
        """La tienda solo muestra el formulario a quien compro el producto."""
        producto = request.query_params.get('producto', '')
        return Response({'puede': producto.isdigit() and compro_producto(request.user, int(producto))})

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)

    def perform_update(self, serializer):
        if serializer.instance.usuario != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("No puede editar esta reseña.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.usuario != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("No puede eliminar esta reseña.")
        instance.delete()
