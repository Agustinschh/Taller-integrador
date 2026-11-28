# Bloque Mundo: cómo funciona el sistema

Explicación funcional de la tienda, sin detalles de programación. Para la parte técnica ver [ARQUITECTURA_TECNICA.md](ARQUITECTURA_TECNICA.md).

## 1. Qué es

Bloque Mundo es un comercio de Concepción del Uruguay que vende sets LEGO y que hasta ahora atendía solo en su local. Esta tienda online le permite vender en todo el país: los clientes eligen productos, los pagan con Mercado Pago y los reciben por correo o los retiran en el local. Los administradores gestionan el catálogo, el stock, las compras y las promociones desde un panel.

## 2. Recorrido del cliente

### Navegar el catálogo

Cualquier persona, aunque no tenga cuenta, puede ver los productos.

- **Menú**: Inicio, Productos, Categorías, Por edad, Por película, Ofertas y Combos.
  - **Categorías**: tipo de set (Technic, City, Creator & Icons, Friends, Speed Champions y Películas y videojuegos).
  - **Por edad**: 0-3, 4-6, 7-11, 12-17 años y 18+.
  - **Por película**: Star Wars, Harry Potter, Marvel, Super Mario y otras franquicias.
- **Catálogo**: muestra todos los productos con filtros combinables por categoría, edad, película, rango de precio y "solo con stock", y se puede ordenar por nombre, precio o novedad.
- **Buscador** en la parte superior, por nombre del producto.
- **Disponibilidad**: cada producto indica si está disponible, si quedan pocas unidades, si es la última unidad o si no tiene stock.
- **Inicio**: carrusel de imágenes, ofertas vigentes, productos destacados, accesos por edad y por película, y novedades.

### Crear una cuenta e iniciar sesión

Para comprar, comentar o guardar favoritos hay que registrarse. El registro pide nombre y apellido, email, contraseña, dirección de envío y código postal. Después se inicia sesión con el email y la contraseña.

### Carrito

- Se agregan productos o combos. Si no inició sesión, la tienda lo lleva al inicio de sesión.
- Si un producto tiene una promoción vigente, se agrega con el precio rebajado.
- El carrito queda guardado: el cliente puede volver otro día y seguir comprando.
- Agregar al carrito no reserva el producto. Si mientras tanto se quedó sin stock, al volver se quita del carrito (o se ajusta la cantidad) y se muestra un aviso.

### Envío

En el carrito, el cliente ingresa su código postal y ve las opciones:

- **Envío a domicilio**: costo básico de $3.500 más un recargo según la zona del código postal.
- **Retiro en el local**: sin costo.
- **Envío gratis**: las compras que superan el monto configurado por el administrador (por defecto $50.000) no pagan envío.

### Pago

1. En el checkout el cliente confirma sus datos y, si tiene, ingresa un **cupón de descuento**.
2. Se crea la compra y se reservan los productos.
3. El cliente paga en la página de **Mercado Pago**, el único medio de pago, con tarjeta, débito o dinero en cuenta.
4. Al volver, la tienda verifica el pago con Mercado Pago:
   - **aprobado**: la compra queda pagada, se genera el **comprobante de compra**, la ventana de Mercado Pago se cierra sola y el cliente es redirigido al inicio;
   - **rechazado**: la compra se cancela y los productos vuelven a estar disponibles;
   - **pendiente**: queda a la espera de la confirmación de Mercado Pago.

### Después de la compra

- **Mis compras**: historial con el estado de cada compra (pendiente de pago, pagado, procesando, enviado, entregado o cancelado).
- **Comprobante**: en el detalle de una compra pagada, "Ver comprobante" lo abre para descargarlo como PDF o imprimirlo, y "Enviar por email" lo manda al email del cliente.
- **Comentarios**: el cliente puede calificar y comentar los productos que compró y pagó. Quien no los compró no puede comentar.
- **Favoritos**: lista de productos guardados para más adelante.

## 3. Panel de administración

Los administradores (el sistema tiene dos, con permisos completos) entran desde el menú de usuario, en "Administrador del panel". El panel tiene seis pestañas:

| Pestaña | Para qué sirve |
|---|---|
| **Catálogo** | Dar de alta, editar y dar de baja productos; cargar la imagen; asignar categoría, edad y película; actualizar el stock; marcar productos destacados. |
| **Combos** | Armar combos con varios productos y un precio especial. |
| **Compras** | Ver todas las compras, buscarlas por número o cliente y avanzarlas a procesando, enviado y entregado. Una compra que nunca se pagó se puede cancelar y el stock se repone. Desde el detalle se ve, descarga o envía por email el comprobante. |
| **Promociones** | Crear descuentos en porcentaje para un producto durante un período (desde y hasta), pausarlos o eliminarlos. Arriba se configura el monto a partir del cual el envío es gratis. |
| **Cupones** | Crear cupones de descuento en porcentaje, con fecha de vencimiento. Cada cupón se usa una sola vez. |
| **Reporte de ventas** | Ingresos, cantidad de compras, ticket promedio, productos más vendidos y exportación a CSV. |

## 4. Requerimientos cubiertos

| Requerimiento | Dónde se cumple |
|---|---|
| Carrito para guardar productos y comprarlos más adelante | Carrito persistente del usuario |
| Listar productos según categorías | Menú Categorías y filtro del catálogo |
| Mostrar disponibilidad (sin stock, pocas unidades, disponible, última unidad) | Tarjetas y detalle de producto |
| Buscador con filtros por edad, película y rango de precio | Catálogo y buscador |
| Único medio de pago: Mercado Pago | Checkout Pro de Mercado Pago |
| Costo de envío según el código postal y costo básico | Cotización en el carrito |
| Envío gratis a partir de un monto configurable | Pestaña Promociones del panel |
| Solo comentan los usuarios que compraron | Comentarios del producto |
| Dos administradores con permisos completos | Usuarios con `es_admin` |
| Gestionar compras, alta de productos y stock | Pestañas Compras y Catálogo |
| Diseño responsive | Toda la tienda y el panel se adaptan al celular |
| Solo usuarios autenticados compran y comentan | Carrito, checkout y comentarios exigen iniciar sesión |
| Registrar nombre y apellido, email, dirección y código postal | Formulario de registro |
| Redirigir al inicio cuando la compra se completa | Pantalla de pago aprobado |
| Destacar productos, promociones y combos | Productos destacados, Ofertas y Combos |
| Promociones definidas por períodos | Pestaña Promociones |
| Cupones en porcentaje | Pestaña Cupones y checkout |
| Sección de productos favoritos | Favoritos |
| Administradores crean promociones, combos y descuentos | Pestañas Promociones, Combos y Cupones |
| Carrusel de imágenes en la página principal | Inicio |

Fuera de alcance, según lo acordado: las cancelaciones de compras ya pagadas y la facturación se gestionan por fuera de la aplicación. El comprobante de compra que genera el sistema no es una factura.
