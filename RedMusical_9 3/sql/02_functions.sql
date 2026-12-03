SET NAMES utf8mb4;
-- =====================================================================
-- Red Musical - 02_functions.sql
-- Funciones y consultas reutilizables de la base de datos (MySQL 8).
--   fn_compatibilidad       FUNCIÓN   % de requisitos de una oferta que cumple un usuario
--   fn_distancia            FUNCIÓN   número de saltos del camino más corto (o NULL si no hay)
--   sp_contactos_comunes    PROCEDURE amigos en común entre dos usuarios (devuelve una tabla)
--   sp_camino_mas_corto     PROCEDURE camino más corto entre dos nodos de la red (BFS)
-- En MySQL una función solo puede devolver un valor escalar, por eso lo que en otros motores
-- sería "una función que devuelve una tabla" se implementa como procedimiento con SELECT final.
-- Usan vistas que se crean en 04_views.sql (MySQL las resuelve al ejecutarse).
-- =====================================================================
DELIMITER $$

-- ---------------------------------------------------------------------
-- 1) Compatibilidad usuario <-> oferta (0-100).
--    = round(100 * requisitos que el usuario cumple / requisitos de la oferta)
-- ---------------------------------------------------------------------
CREATE FUNCTION fn_compatibilidad(p_usuario VARCHAR(20), p_oferta VARCHAR(20))
RETURNS INT
READS SQL DATA
BEGIN
    RETURN COALESCE((
        SELECT CAST(ROUND(100.0 * COUNT(uh.habilidad) / NULLIF(COUNT(r.habilidad), 0)) AS SIGNED)
          FROM oferta_requisito r
          LEFT JOIN usuario_habilidad uh
                 ON uh.habilidad = r.habilidad AND uh.usuario_id = p_usuario
         WHERE r.oferta_id = p_oferta), 0);
END$$

-- ---------------------------------------------------------------------
-- 2) Distancia (saltos) entre dos nodos de la red; NULL si no hay camino.
--    Los nodos se identifican como 'tipo:id' (usuario:U1, empresa:E3, habilidad:Bajo...).
--    Búsqueda en anchura con una CTE recursiva por niveles sobre v_grafo_aristas
--    (cada nodo se guarda con el nivel en que se alcanza: no hay explosión de caminos).
--    Si p_solo_conexiones es TRUE solo usa relaciones CONECTA_CON (entre usuarios).
-- ---------------------------------------------------------------------
CREATE FUNCTION fn_distancia(p_origen VARCHAR(255), p_destino VARCHAR(255),
                             p_max INT, p_solo_conexiones BOOLEAN)
RETURNS INT
READS SQL DATA
BEGIN
    DECLARE v_saltos INT DEFAULT NULL;
    IF p_origen IS NULL OR p_destino IS NULL OR p_origen = p_destino THEN
        RETURN NULL;
    END IF;

    WITH RECURSIVE aristas AS (
        SELECT origen, destino FROM v_grafo_aristas
         WHERE NOT p_solo_conexiones OR rel = 'CONECTA_CON'
    ), bfs (nodo, nivel) AS (
        SELECT p_origen, 0
        UNION                                   -- UNION (no ALL): descarta pares nodo/nivel repetidos
        SELECT a.destino, b.nivel + 1
          FROM bfs b JOIN aristas a ON a.origen = b.nodo
         WHERE b.nivel < p_max
    )
    SELECT MIN(nivel) INTO v_saltos FROM bfs WHERE nodo = p_destino;
    RETURN v_saltos;
END$$

-- ---------------------------------------------------------------------
-- 3) Contactos en común entre dos usuarios (amigos de ambos).
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_contactos_comunes(IN p_a VARCHAR(20), IN p_b VARCHAR(20))
BEGIN
    SELECT DISTINCT c.id, c.nombre, c.rol
      FROM v_conexion_bi x
      JOIN v_conexion_bi y ON y.usuario = x.contacto AND y.contacto = p_b
      JOIN usuario c       ON c.id = x.contacto
     WHERE x.usuario = p_a AND p_a <> p_b
     ORDER BY c.nombre;
END$$

-- ---------------------------------------------------------------------
-- 4) Camino más corto entre dos nodos. Devuelve UNA fila (nodos, tipos, rels, saltos)
--    con arreglos JSON, o 0 filas si no existe camino.
--    1º calcula el nivel de cada nodo (BFS) en una tabla temporal; 2º reconstruye el
--    camino hacia atrás eligiendo en cada paso el predecesor de menor id del nivel anterior.
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_camino_mas_corto(IN p_origen VARCHAR(255), IN p_destino VARCHAR(255),
                                     IN p_max INT, IN p_solo_conexiones BOOLEAN)
main: BEGIN
    DECLARE v_saltos INT DEFAULT NULL;
    DECLARE v_nivel  INT;
    DECLARE v_actual VARCHAR(255);
    DECLARE v_prev   VARCHAR(255);
    DECLARE v_rel    VARCHAR(30);
    DECLARE v_nombre VARCHAR(100);
    DECLARE v_tipo   VARCHAR(20);
    DECLARE l_nodos  JSON;
    DECLARE l_tipos  JSON;
    DECLARE l_rels   JSON;

    IF p_origen IS NULL OR p_destino IS NULL OR p_origen = p_destino THEN
        LEAVE main;
    END IF;

    DROP TEMPORARY TABLE IF EXISTS tmp_bfs;
    CREATE TEMPORARY TABLE tmp_bfs (nodo VARCHAR(255) NOT NULL PRIMARY KEY, nivel INT NOT NULL);

    INSERT INTO tmp_bfs (nodo, nivel)
    WITH RECURSIVE aristas AS (
        SELECT origen, destino FROM v_grafo_aristas
         WHERE NOT p_solo_conexiones OR rel = 'CONECTA_CON'
    ), bfs (nodo, nivel) AS (
        SELECT p_origen, 0
        UNION
        SELECT a.destino, b.nivel + 1
          FROM bfs b JOIN aristas a ON a.origen = b.nodo
         WHERE b.nivel < p_max
    )
    SELECT nodo, MIN(nivel) FROM bfs GROUP BY nodo;

    SELECT nivel INTO v_saltos FROM tmp_bfs WHERE nodo = p_destino;
    IF v_saltos IS NULL THEN
        DROP TEMPORARY TABLE tmp_bfs;
        LEAVE main;
    END IF;

    -- Reconstruir el camino de atrás hacia adelante
    SET l_nodos = JSON_ARRAY(), l_tipos = JSON_ARRAY(), l_rels = JSON_ARRAY();
    SET v_actual = p_destino, v_nivel = v_saltos;
    paso: LOOP
        SET v_nombre = NULL, v_tipo = NULL;
        SELECT n.nombre, n.tipo INTO v_nombre, v_tipo FROM v_nodos n WHERE n.clave = v_actual LIMIT 1;
        SET l_nodos = JSON_ARRAY_INSERT(l_nodos, '$[0]', v_nombre),
            l_tipos = JSON_ARRAY_INSERT(l_tipos, '$[0]', v_tipo);
        IF v_nivel = 0 THEN
            LEAVE paso;
        END IF;

        SET v_prev = NULL, v_rel = NULL;
        SELECT a.origen, a.rel INTO v_prev, v_rel
          FROM v_grafo_aristas a
          JOIN tmp_bfs d ON d.nodo = a.origen
         WHERE a.destino = v_actual
           AND d.nivel = v_nivel - 1
           AND (NOT p_solo_conexiones OR a.rel = 'CONECTA_CON')
         ORDER BY a.origen, a.rel
         LIMIT 1;

        SET l_rels   = JSON_ARRAY_INSERT(l_rels, '$[0]', v_rel),
            v_actual = v_prev,
            v_nivel  = v_nivel - 1;
    END LOOP paso;

    DROP TEMPORARY TABLE tmp_bfs;
    SELECT l_nodos AS nodos, l_tipos AS tipos, l_rels AS rels, v_saltos AS saltos;
END$$

DELIMITER ;
