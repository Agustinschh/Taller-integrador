"""
Ejecutor de tests de Bloque Mundo.

Las tablas del negocio no las crea Django (managed = False): salen de los
scripts SQL de la carpeta database/. Por eso, antes de los tests se crea una
base de prueba vacia, se ejecutan los scripts (tablas, triggers, vistas y
procedimientos) y recien despues se crean las tablas internas de Django.
Al terminar, la base de prueba se borra.
"""
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.db import connections
from django.test.runner import DiscoverRunner

CARPETA_SQL = Path(settings.BASE_DIR).resolve().parent.parent / 'database'
SCRIPTS = [
    '01_creacion_bbdd_reglas_controles.sql',
    '03_creacion_triggers.sql',
    '05_vistas_consultas.sql',
    '06_stored_procedures_funciones.sql',
]


def ejecutar_scripts(connection):
    with connection.cursor() as cursor:
        for nombre in SCRIPTS:
            sql = (CARPETA_SQL / nombre).read_text(encoding='utf-8')
            if nombre.startswith('05_'):
                # Solo se crean las vistas; las consultas de ejemplo se omiten
                sql = sql.split('-- Consultas de interes de ejemplo')[0]
            cursor.execute(sql)


class BloqueMundoTestRunner(DiscoverRunner):
    def setup_databases(self, **kwargs):
        connection = connections['default']
        nombre_original = connection.settings_dict['NAME']

        nombre_prueba = connection.creation._create_test_db(
            verbosity=self.verbosity, autoclobber=not self.interactive, keepdb=False,
        )
        connection.close()
        settings.DATABASES['default']['NAME'] = nombre_prueba
        connection.settings_dict['NAME'] = nombre_prueba

        ejecutar_scripts(connection)
        call_command('migrate', verbosity=0, interactive=False, database='default')

        return [(connection, nombre_original, True)]
