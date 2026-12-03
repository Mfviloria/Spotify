SET NAMES utf8mb4;
-- =====================================================================
-- Red Musical - 04_views.sql
-- Vistas (la API las consulta en lugar de repetir JOINs).
--   v_conexion_bi            conexiones en ambos sentidos (A->B y B->A)
--   v_ofertas_detalle        oferta + empresa + requisitos      (combina 3 tablas)
--   v_postulaciones_detalle  postulación + usuario + oferta + empresa (combina 4 tablas)
--   v_grado_usuarios         número de conexiones por usuario   (analítica)
--   v_demanda_habilidades    cuántas ofertas exigen cada habilidad
--   v_nodos / v_grafo_aristas / v_grafo_aristas_dirigidas   la red como grafo (caminos y visualización)
-- En MySQL los "arreglos" son JSON: [..] ordenado = GROUP_CONCAT(JSON_QUOTE(x) ORDER BY x) entre corchetes.
-- =====================================================================

CREATE OR REPLACE VIEW v_conexion_bi AS
    SELECT usuario_a AS usuario, usuario_b AS contacto, desde FROM conexion
    UNION ALL
    SELECT usuario_b, usuario_a, desde FROM conexion;

CREATE OR REPLACE VIEW v_ofertas_detalle AS
    SELECT o.id            AS oferta_id,
           o.titulo        AS oferta,
           o.tipo          AS tipo,
           o.descripcion   AS descripcion,
           e.id            AS empresa_id,
           e.nombre        AS empresa,
           e.ciudad        AS ciudad,
           COALESCE(CAST(CONCAT('[', GROUP_CONCAT(JSON_QUOTE(r.habilidad) ORDER BY r.habilidad SEPARATOR ','), ']') AS JSON),
                    JSON_ARRAY()) AS habilidades
      FROM oferta o
      JOIN empresa e ON e.id = o.empresa_id
      LEFT JOIN oferta_requisito r ON r.oferta_id = o.id
     GROUP BY o.id, e.id;

CREATE OR REPLACE VIEW v_postulaciones_detalle AS
    SELECT p.usuario_id,
           u.nombre   AS usuario,
           u.rol      AS rol,
           u.ciudad   AS ciudad,
           u.email    AS email,
           p.oferta_id,
           o.titulo   AS oferta,
           o.empresa_id,
           e.nombre   AS empresa,
           p.fecha,
           p.estado,
           p.decidido,
           p.avisada
      FROM postulacion p
      JOIN usuario u ON u.id = p.usuario_id
      JOIN oferta  o ON o.id = p.oferta_id
      JOIN empresa e ON e.id = o.empresa_id;

CREATE OR REPLACE VIEW v_grado_usuarios AS
    SELECT u.id, u.nombre AS usuario, COUNT(cb.contacto) AS conexiones
      FROM usuario u
      LEFT JOIN v_conexion_bi cb ON cb.usuario = u.id
     GROUP BY u.id;

CREATE OR REPLACE VIEW v_demanda_habilidades AS
    SELECT habilidad, COUNT(*) AS ofertas
      FROM oferta_requisito
     GROUP BY habilidad;

-- Nodos del grafo: la clave es 'tipo:id'
CREATE OR REPLACE VIEW v_nodos AS
    SELECT CONCAT('usuario:',   id)     AS clave, 'Usuario'   AS tipo, nombre AS nombre,
           rol AS rol, ciudad AS ciudad, CAST(NULL AS CHAR(20)) AS subtipo FROM usuario
    UNION ALL
    SELECT CONCAT('empresa:',   id),   'Empresa',   nombre, NULL, ciudad, tipo FROM empresa
    UNION ALL
    SELECT CONCAT('oferta:',    id),   'Oferta',    titulo, NULL, NULL,   tipo FROM oferta
    UNION ALL
    SELECT CONCAT('habilidad:', nombre), 'Habilidad', nombre, NULL, NULL, NULL FROM habilidad
    UNION ALL
    SELECT CONCAT('proyecto:',  id),   'Proyecto',  nombre, NULL, NULL,   tipo FROM proyecto;

-- Relaciones con su sentido original (se usan para dibujar el grafo)
CREATE OR REPLACE VIEW v_grafo_aristas_dirigidas AS
    SELECT CONCAT('usuario:', usuario_a)   AS origen, CONCAT('usuario:', usuario_b)    AS destino, 'CONECTA_CON' AS rel FROM conexion
    UNION ALL
    SELECT CONCAT('usuario:', usuario_id),  CONCAT('empresa:', empresa_id),  'TRABAJA_EN'      FROM trabaja_en
    UNION ALL
    SELECT CONCAT('usuario:', usuario_id),  CONCAT('habilidad:', habilidad), 'TIENE_HABILIDAD' FROM usuario_habilidad
    UNION ALL
    SELECT CONCAT('usuario:', usuario_id),  CONCAT('proyecto:', proyecto_id),'PARTICIPA_EN'    FROM participacion
    UNION ALL
    SELECT CONCAT('usuario:', usuario_id),  CONCAT('oferta:', oferta_id),    'POSTULA_A'       FROM postulacion
    UNION ALL
    SELECT CONCAT('empresa:', empresa_id),  CONCAT('oferta:', id),           'PUBLICA'         FROM oferta
    UNION ALL
    SELECT DISTINCT CONCAT('usuario:', p.usuario_id), CONCAT('empresa:', o.empresa_id), 'ACEPTADO_POR'
      FROM postulacion p JOIN oferta o ON o.id = p.oferta_id WHERE p.estado = 'aceptada'
    UNION ALL
    SELECT CONCAT('oferta:', oferta_id),    CONCAT('habilidad:', habilidad), 'REQUIERE'        FROM oferta_requisito;

-- La misma red sin sentido (cada arista en ambas direcciones): la usa fn_distancia / sp_camino_mas_corto
CREATE OR REPLACE VIEW v_grafo_aristas AS
    SELECT origen, destino, rel FROM v_grafo_aristas_dirigidas
    UNION ALL
    SELECT destino, origen, rel FROM v_grafo_aristas_dirigidas;
