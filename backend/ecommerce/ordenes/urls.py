from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import OrdenViewSet, AdminOrdenViewSet

router = DefaultRouter()
router.register(r'ordenes', OrdenViewSet, basename='orden')
router.register(r'admin', AdminOrdenViewSet, basename='orden-admin')

urlpatterns = [
    path('', include(router.urls)),
]
