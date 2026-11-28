from django.db import models
from ordenes.models import Orden


class Envio(models.Model):
    """Tabla envio del DER (una por compra)."""
    ESTADO_CHOICES = [
        ('PREPARACION', 'En preparación'),
        ('EN_CAMINO', 'En camino'),
        ('ENTREGADO', 'Entregado'),
    ]
    TIPO_CHOICES = [
        ('delivery', 'Envío a domicilio'),
        ('retiro', 'Retiro en el local'),
    ]

    id = models.AutoField(primary_key=True, db_column='id_envio')
    orden = models.OneToOneField(
        Orden,
        on_delete=models.CASCADE,
        related_name='envio',
        db_column='id_compra',
    )
    direccion = models.CharField(max_length=150, db_column='direccion_destino')
    costo = models.DecimalField(max_digits=10, decimal_places=2, default=0, db_column='costo')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='PREPARACION', db_column='envio_estado')
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='delivery', db_column='tipo_entrega')

    class Meta:
        db_table = 'envio'
        managed = False
        verbose_name = 'Envío'
        verbose_name_plural = 'Envíos'

    def __str__(self):
        return f"Envío #{self.id} - Compra #{self.orden_id} ({self.get_estado_display()})"


class ConfiguracionEnvio(models.Model):
    """
    Monto a partir del cual el envio es gratis (lo cambia el administrador).
    El costo base del envio lo calcula la funcion calcular_costo_envio().
    """
    id = models.AutoField(primary_key=True, db_column='id_configuracion')
    monto_envio_gratis = models.DecimalField(max_digits=10, decimal_places=2, default=50000, db_column='monto_envio_gratis')

    class Meta:
        db_table = 'configuracion_envio'
        managed = False
        verbose_name = "Configuración de envío"
        verbose_name_plural = "Configuración de envío"

    @classmethod
    def monto_gratis(cls):
        config = cls.objects.first()
        return config.monto_envio_gratis if config else 50000

    def __str__(self):
        return f"Envío gratis desde ${self.monto_envio_gratis:,.0f}"
