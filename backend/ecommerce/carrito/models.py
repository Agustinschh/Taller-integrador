from django.db import models
from usuarios.models import Usuario


class Carrito(models.Model):
    """
    Tabla carrito del DER: un carrito por usuario (relacion 1:1).
    Los productos del carrito estan en la tabla linea_carrito, que se
    maneja con SQL porque tiene clave primaria compuesta.
    """
    id = models.AutoField(primary_key=True, db_column='id_carrito')
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        related_name='carrito',
        db_column='id_usuario',
    )
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0, db_column='total')

    class Meta:
        db_table = 'carrito'
        managed = False

    def __str__(self):
        return f"Carrito #{self.id} - {self.usuario} (${self.total})"
