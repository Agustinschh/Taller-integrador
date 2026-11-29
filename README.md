# Bloque Mundo - Ecommerce de productos LEGO

Tienda online para la venta de sets LEGO a nivel nacional. Proyecto integrador de la materia Taller de Integración (Licenciatura en Sistemas de Información).

- Catálogo con categorías, filtros por edad, película y rango de precio, y disponibilidad de stock.
- Carrito y compra solo para usuarios registrados.
- Pago con Mercado Pago (Checkout Pro) y comprobante de compra para descargar o enviar por email.
- Costo de envío según el código postal y envío gratis desde un monto configurable.
- Promociones por período, combos, cupones en porcentaje y favoritos.
- Comentarios solo de clientes que compraron el producto.
- Panel de administración para gestionar compras, productos y stock.

## Documentación

- [EXPLICATIVO_SISTEMA.md](EXPLICATIVO_SISTEMA.md): cómo funciona la tienda y el panel de administración, y qué requerimiento cubre cada parte.
- [ARQUITECTURA_TECNICA.md](ARQUITECTURA_TECNICA.md): arquitectura, módulos, endpoints de la API, seguridad y pruebas.
- [database/README.md](database/README.md): scripts de la base de datos y cambios respecto del modelo aprobado.

## Tecnologías

| Parte | Tecnología |
|---|---|
| Backend | Python 3.12, Django 4.2, Django REST Framework, JWT |
| Base de datos | PostgreSQL 17 o superior (tablas, triggers, vistas y procedimientos en PL/pgSQL) |
| Frontend | React, Vite, Tailwind CSS |
| Pagos | Mercado Pago (SDK de Python) |

## Estructura del proyecto

```
Taller-integrador/
├── backend/ecommerce/     API en Django (una app por módulo: productos, carrito, ordenes, pagos, envios, ...)
│   └── tests/             Pruebas automáticas
├── database/              Scripts SQL de la base de datos (ver database/README.md)
└── frontend/tienda/       Tienda en React
```

## Instalación local

Requisitos: Python 3.12, Node.js 20 o superior y PostgreSQL 17 o superior.

### 1. Base de datos

La base se crea con los scripts de la carpeta `database/`, en este orden:

```bash
createdb -U postgres bloque_mundo
psql -U postgres -d bloque_mundo -f database/01_creacion_bbdd_reglas_controles.sql
psql -U postgres -d bloque_mundo -f database/03_creacion_triggers.sql
psql -U postgres -d bloque_mundo -f database/05_vistas_consultas.sql
psql -U postgres -d bloque_mundo -f database/06_stored_procedures_funciones.sql
psql -U postgres -d bloque_mundo -f database/08_catalogo_tienda.sql
```

Si PostgreSQL no usa el puerto 5432, agregar `-p <puerto>` a cada comando. También se pueden ejecutar los scripts desde pgAdmin (Query Tool), en el mismo orden.

### 2. Backend

```bash
cd backend/ecommerce
python3 -m venv venv
source venv/bin/activate          # En Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # Completar la contraseña de PostgreSQL y las credenciales de Mercado Pago
python manage.py migrate          # Crea solo las tablas internas de Django (sesiones, admin)
python manage.py createsuperuser  # Crear los administradores (se pide email y contraseña)
python manage.py runserver
```

La API queda en `http://127.0.0.1:8000/api/` y la documentación de los endpoints en `http://127.0.0.1:8000/api/swagger/`. El panel de administración está en `http://127.0.0.1:8000/admin/`.

### 3. Frontend

En otra terminal:

```bash
cd frontend/tienda
npm install
npm run dev
```

La tienda queda en `http://localhost:5173`. Vite redirige las llamadas a `/api` al backend.

## Variables de entorno

Se configuran en `backend/ecommerce/.env` (ver `.env.example`). Ese archivo no se sube al repositorio.

| Variable | Para qué sirve |
|---|---|
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Conexión a PostgreSQL |
| `MERCADOPAGO_ACCESS_TOKEN`, `MERCADOPAGO_PUBLIC_KEY` | Credenciales de Mercado Pago (de prueba para desarrollo) |
| `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | Envío del comprobante de compra con el botón "Enviar por email". Si `EMAIL_HOST` queda vacío, el mail se muestra en la consola del servidor |

## Probar un pago

Con credenciales de prueba de Mercado Pago, al pagar hay que iniciar sesión en Mercado Pago con el usuario comprador de prueba de la cuenta (lo tiene el equipo, no se publica en el repositorio) o usar las tarjetas de prueba de la documentación de Mercado Pago.

## Pruebas automáticas

```bash
cd backend/ecommerce
python manage.py test
```

Las pruebas crean una base temporal con los scripts de `database/`, así que también verifican los triggers y procedimientos almacenados.
