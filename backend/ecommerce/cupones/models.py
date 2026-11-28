from django.db import models
from django.utils import timezone


class Cupon(models.Model):
    """
    Tabla cupon del DER. Cupon de descuento en porcentaje y de un solo uso:
    el procedimiento pr_concretar_compra lo marca como usado.
    """
    id = models.AutoField(primary_key=True, db_column='id_cupon')
    codigo = models.CharField(max_length=30, unique=True, db_column='codigo')
    porcentaje_descuento = models.DecimalField(max_digits=5, decimal_places=2, db_column='porcentaje')
    usado = models.BooleanField(default=False, db_column='usado')
    fecha_fin = models.DateTimeField(db_column='fecha_vencimiento', verbose_name='Fecha de vencimiento')

    class Meta:
        db_table = 'cupon'
        managed = False
        verbose_name = "Cupón"
        verbose_name_plural = "Cupones"

    def save(self, *args, **kwargs):
        self.codigo = self.codigo.upper().strip()
        super().save(*args, **kwargs)

    def is_valid(self):
        return not self.usado and self.fecha_fin > timezone.now()

    def __str__(self):
        return f"{self.codigo} - {self.porcentaje_descuento}%"
