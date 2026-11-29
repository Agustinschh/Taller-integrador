from django.db import models
from ordenes.models import Orden


class Pago(models.Model):
    """Tabla pago del DER (un pago por compra, unico metodo: Mercado Pago)."""
    ESTADO_CHOICES = [
        ('PENDIENTE', 'Pendiente'),
        ('APROBADO', 'Aprobado'),
        ('CANCELADO', 'Cancelado'),
    ]

    id = models.AutoField(primary_key=True, db_column='id_pago')
    orden = models.OneToOneField(
        Orden,
        on_delete=models.CASCADE,
        related_name='pago',
        db_column='id_compra',
    )
    monto = models.DecimalField(max_digits=10, decimal_places=2, db_column='monto')
    metodo_pago = models.CharField(max_length=20, default='MERCADOPAGO', editable=False, db_column='metodo_pago')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='PENDIENTE', db_column='estado_pago')
    fecha = models.DateTimeField(auto_now_add=True, db_column='fecha_pago')
    preference_id = models.CharField(max_length=100, null=True, blank=True, db_column='id_preferencia_mp')
    payment_id = models.CharField(max_length=100, null=True, blank=True, db_column='id_pago_mp')
    payment_type = models.CharField(max_length=50, null=True, blank=True, db_column='tipo_pago_mp')

    class Meta:
        db_table = 'pago'
        managed = False

    def __str__(self):
        return f"Pago #{self.id} - Compra #{self.orden_id} - {self.estado} (${self.monto})"
