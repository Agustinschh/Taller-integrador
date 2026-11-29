from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models


class UsuarioManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('El correo electrónico es obligatorio')
        extra_fields.pop('is_superuser', None)
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields['is_staff'] = True
        extra_fields.setdefault('first_name', 'Admin')
        extra_fields.setdefault('last_name', 'Bloque Mundo')
        extra_fields.setdefault('direccion', 'Local Bloque Mundo')
        extra_fields.setdefault('codigo_postal', '3260')
        return self.create_user(email, password, **extra_fields)


class Usuario(AbstractBaseUser):
    """
    Tabla usuario del DER. Se inicia sesion con el correo y la contraseña.
    es_admin = True le da al usuario permisos completos de administrador.
    """
    id = models.AutoField(primary_key=True, db_column='id_usuario')
    first_name = models.CharField(max_length=50, db_column='nombre')
    last_name = models.CharField(max_length=50, db_column='apellido')
    email = models.EmailField(max_length=100, unique=True, db_column='correo')
    direccion = models.CharField(max_length=150, db_column='direccion')
    codigo_postal = models.CharField(max_length=10, db_column='codigo_postal')
    is_staff = models.BooleanField(default=False, db_column='es_admin')
    password = models.CharField(max_length=128, db_column='contrasena')
    last_login = models.DateTimeField(null=True, blank=True, db_column='ultimo_acceso')
    is_active = models.BooleanField(default=True, db_column='activo')

    objects = UsuarioManager()

    USERNAME_FIELD = 'email'
    EMAIL_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    class Meta:
        db_table = 'usuario'
        managed = False
        ordering = ['last_name', 'first_name']

    # Los administradores tienen todos los permisos (requerimiento: dos
    # administradores con permisos completos), por eso no se usan grupos.
    @property
    def is_superuser(self):
        return self.is_staff

    def has_perm(self, perm, obj=None):
        return self.is_active and self.is_staff

    def has_perms(self, perm_list, obj=None):
        return self.is_active and self.is_staff

    def has_module_perms(self, app_label):
        return self.is_active and self.is_staff

    @property
    def username(self):
        # Compatibilidad: algunas pantallas muestran "username"
        return self.email

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self):
        return self.first_name or self.email

    def __str__(self):
        return self.get_full_name() or self.email
