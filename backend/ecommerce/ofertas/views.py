from rest_framework import generics, permissions, viewsets
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.pagination import PageNumberPagination
from django.utils import timezone
from .models import Oferta, Combo
from .serializers import OfertaSerializer, ComboSerializer, PromocionAdminSerializer


class OfertasActivasListView(generics.ListAPIView):
    serializer_class = OfertaSerializer
    pagination_class = None 
    
    def get_queryset(self):
        now = timezone.now()
        return Oferta.objects.filter(
            activo=True,
            fecha_inicio__lte=now,
            fecha_fin__gte=now,
        ).select_related('producto', 'producto__categoria', 'producto__edad', 'producto__pelicula')


class OfertaDetailView(generics.RetrieveAPIView):
    queryset = Oferta.objects.all()
    serializer_class = OfertaSerializer


class ComboListView(generics.ListCreateAPIView):
    serializer_class = ComboSerializer
    pagination_class = None
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAdminUser()]
        return [permissions.AllowAny()]

    def get_queryset(self):
        # Si el usuario es staff o solicita admin_view
        is_admin_req = self.request.query_params.get('admin_view') == 'true'
        if (self.request.user and self.request.user.is_staff) or is_admin_req:
            queryset = Combo.objects.all().prefetch_related(
                'items__producto',
                'items__producto__categoria',
                'items__producto__edad',
                'items__producto__pelicula',
            )
        else:
            queryset = Combo.objects.filter(activo=True).prefetch_related(
                'items__producto',
                'items__producto__categoria',
                'items__producto__edad',
                'items__producto__pelicula',
            )
        
        tema = self.request.query_params.get('tema')
        if tema and tema != 'todos':
            queryset = queryset.filter(tema__iexact=tema)
        
        destacado = self.request.query_params.get('destacado')
        if destacado == 'true':
            queryset = queryset.filter(destacado=True)
            
        return queryset


class ComboDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ComboSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [permissions.IsAdminUser()]
        return [permissions.AllowAny()]

    def get_queryset(self):
        return Combo.objects.all().prefetch_related(
            'items__producto',
            'items__producto__categoria',
            'items__producto__edad',
            'items__producto__pelicula',
        )

    def perform_destroy(self, instance):
        instance.delete()


class PromocionAdminViewSet(viewsets.ModelViewSet):
    """Promociones (vigentes y vencidas) para el panel de administracion."""
    serializer_class = PromocionAdminSerializer
    permission_classes = [permissions.IsAdminUser]
    pagination_class = None
    queryset = Oferta.objects.select_related('producto').order_by('-fecha_inicio')
