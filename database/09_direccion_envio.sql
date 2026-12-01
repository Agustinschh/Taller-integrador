-- Agrega a la tabla envio los datos de la direccion de envio a domicilio.
-- Solo hace falta en una base creada antes de este cambio: el script 01
-- ya incluye estas columnas. Se puede ejecutar mas de una vez.

ALTER TABLE envio ADD COLUMN IF NOT EXISTS departamento  VARCHAR(30);
ALTER TABLE envio ADD COLUMN IF NOT EXISTS localidad     VARCHAR(80);
ALTER TABLE envio ADD COLUMN IF NOT EXISTS provincia     VARCHAR(50);
ALTER TABLE envio ADD COLUMN IF NOT EXISTS codigo_postal VARCHAR(10);
