from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import OfertasActivasListView, OfertaDetailView, ComboListView, ComboDetailView, PromocionAdminViewSet

app_name = 'ofertas'

router = DefaultRouter()
router.register(r'promociones', PromocionAdminViewSet, basename='promocion-admin')

urlpatterns = [
    path('', OfertasActivasListView.as_view(), name='ofertas-activas'),
    path('<int:pk>/', OfertaDetailView.as_view(), name='oferta-detail'),
    path('combos/', ComboListView.as_view(), name='combo-list'),
    path('combos/<int:pk>/', ComboDetailView.as_view(), name='combo-detail'),
    path('admin/', include(router.urls)),
]