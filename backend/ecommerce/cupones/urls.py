from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CuponViewSet, CuponAdminViewSet

router = DefaultRouter()
router.register(r'admin', CuponAdminViewSet, basename='cupon-admin')
router.register(r'', CuponViewSet, basename='cupon')

urlpatterns = [
    path('', include(router.urls)),
]
