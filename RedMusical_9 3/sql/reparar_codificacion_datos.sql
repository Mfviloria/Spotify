SET NAMES utf8mb4;
UPDATE notificacion
   SET mensaje = CONVERT(CAST(CONVERT(mensaje USING latin1) AS BINARY) USING utf8mb4)
 WHERE mensaje LIKE '%Ã%' OR mensaje LIKE '%Â%';
