from django.db import models
from usuarios.models import Usuario
from productos.models import Producto


class Deseo(models.Model):
    """Tabla favorito: productos favoritos de cada usuario."""
    id = models.AutoField(primary_key=True, db_column='id_favorito')
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='deseos', db_column='id_usuario')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='deseos', db_column='id_producto')
    fecha = models.DateTimeField(auto_now_add=True, db_column='fecha')

    class Meta:
        db_table = 'favorito'
        managed = False
        unique_together = ['usuario', 'producto']
        verbose_name = 'Favorito'
        verbose_name_plural = 'Favoritos'

    def __str__(self):
        return f"{self.usuario} - {self.producto.nombre}"
