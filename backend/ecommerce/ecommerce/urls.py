from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularSwaggerView, SpectacularRedocView, SpectacularAPIView
from rest_framework.routers import DefaultRouter
from usuarios.views import UsuarioViewSet
from productos.views import ProductoViewSet, EdadViewSet, PeliculaViewSet
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from carrito.views import CarritoViewSet
from deseos.views import DeseoViewSet
from categorias.views import CategoriaViewSet
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from ofertas.views import ComboListView, ComboDetailView

router = DefaultRouter()
router.register(r'productos', ProductoViewSet, basename='producto') 
router.register(r'carrito', CarritoViewSet, basename='carrito') 
router.register(r'deseos', DeseoViewSet, basename='deseos')
router.register(r'categorias', CategoriaViewSet, basename='categoria')
router.register(r'edades', EdadViewSet, basename='edad')
router.register(r'peliculas', PeliculaViewSet, basename='pelicula')  


usuarios_router = DefaultRouter()
usuarios_router.register(r'usuarios-admin', UsuarioViewSet, basename='usuario-admin')

urlpatterns = [
    path('admin/', admin.site.urls),


    path('', RedirectView.as_view(url='/api/swagger/', permanent=False)),


    path('api/', include('usuarios.urls')),


    path('api/', include(router.urls)),
    path('api/', include(usuarios_router.urls)),
    

    path('api/ofertas/', include('ofertas.urls')),
    path('api/combos/', include([
        path('', ComboListView.as_view(), name='combos-root'),
        path('<int:pk>/', ComboDetailView.as_view(), name='combos-detail-root'),
    ])),

    path('api/ordenes/', include('ordenes.urls')),
    

    path('api/pagos/', include('pagos.urls')),

    path('api/reseñas/', include('reseñas.urls')),
    path('api/resenas/', include('reseñas.urls')),
    path('api/cupones/', include('cupones.urls')),
    path('api/envios/', include('envios.urls')),

    path('api/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    # Ruta que usa el frontend para renovar la sesion
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh_frontend'),


    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/swagger/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)