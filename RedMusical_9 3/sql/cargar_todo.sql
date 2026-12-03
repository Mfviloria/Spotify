SET NAMES utf8mb4;
USE `Spotify`;
-- ===== 01_schema =====
-- =====================================================================
-- Red Musical - 01_schema.sql
-- Modelo relacional normalizado (3FN) en MySQL 8.
-- Se ejecuta automáticamente al crear el contenedor de la base de datos.
-- Notas MySQL:
--   * No existen índices parciales: el correo único usa un índice funcional que ignora los ''.
--   * MySQL no permite CHECK sobre columnas con clave foránea ON DELETE CASCADE:
--     las reglas "a < b" (conexion) y "de <> para" (solicitud_conexion) viven en triggers.
-- =====================================================================
SET NAMES utf8mb4;

-- ---------------------------------------------------------------------
-- Entidades
-- ---------------------------------------------------------------------
CREATE TABLE habilidad (
    nombre     VARCHAR(40) PRIMARY KEY,
    categoria  VARCHAR(20)
);

CREATE TABLE usuario (
    id         VARCHAR(20) PRIMARY KEY,
    nombre     VARCHAR(80)  NOT NULL,
    rol        VARCHAR(80)  NOT NULL DEFAULT '',        -- rol musical (Cantante, Productor...)
    ciudad     VARCHAR(80)  NOT NULL DEFAULT '',
    email      VARCHAR(254) NOT NULL DEFAULT '',
    pwd_hash   TEXT                                      -- NULL = cuenta sin contraseña aún
);
-- La colación utf8mb4_0900_ai_ci compara sin distinguir mayúsculas; NULLIF deja fuera los ''.
CREATE UNIQUE INDEX uq_usuario_email ON usuario ((NULLIF(email, '')));

CREATE TABLE empresa (
    id         VARCHAR(20) PRIMARY KEY,
    nombre     VARCHAR(80)  NOT NULL,
    tipo       VARCHAR(20)  NOT NULL DEFAULT 'label'
               CHECK (tipo IN ('label', 'estudio', 'festival', 'otro')),
    ciudad     VARCHAR(80)  NOT NULL DEFAULT '',
    email      VARCHAR(254) NOT NULL DEFAULT '',
    pwd_hash   TEXT
);
CREATE UNIQUE INDEX uq_empresa_email ON empresa ((NULLIF(email, '')));

CREATE TABLE proyecto (
    id         VARCHAR(20) PRIMARY KEY,
    nombre     VARCHAR(80) NOT NULL,
    tipo       VARCHAR(10) NOT NULL DEFAULT 'single'
               CHECK (tipo IN ('single', 'EP', 'album')),
    anio       INTEGER     NOT NULL DEFAULT (YEAR(CURDATE()))
);

CREATE TABLE oferta (
    id          VARCHAR(20) PRIMARY KEY,
    empresa_id  VARCHAR(20)  NOT NULL,
    titulo      VARCHAR(100) NOT NULL,
    tipo        VARCHAR(15)  NOT NULL DEFAULT 'concierto'
                CHECK (tipo IN ('concierto', 'sesion', 'colaboracion')),
    descripcion VARCHAR(300),
    CONSTRAINT fk_oferta_empresa FOREIGN KEY (empresa_id) REFERENCES empresa(id) ON DELETE CASCADE,
    INDEX ix_oferta_empresa (empresa_id)
);

-- ---------------------------------------------------------------------
-- Relaciones N:M y de negocio
-- ---------------------------------------------------------------------
CREATE TABLE usuario_habilidad (
    usuario_id VARCHAR(20) NOT NULL,
    habilidad  VARCHAR(40) NOT NULL,
    nivel      SMALLINT    NOT NULL DEFAULT 3 CHECK (nivel BETWEEN 1 AND 5),
    PRIMARY KEY (usuario_id, habilidad),
    CONSTRAINT fk_uh_usuario   FOREIGN KEY (usuario_id) REFERENCES usuario(id)      ON DELETE CASCADE,
    CONSTRAINT fk_uh_habilidad FOREIGN KEY (habilidad)  REFERENCES habilidad(nombre) ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE oferta_requisito (
    oferta_id  VARCHAR(20) NOT NULL,
    habilidad  VARCHAR(40) NOT NULL,
    PRIMARY KEY (oferta_id, habilidad),
    CONSTRAINT fk_or_oferta    FOREIGN KEY (oferta_id) REFERENCES oferta(id)        ON DELETE CASCADE,
    CONSTRAINT fk_or_habilidad FOREIGN KEY (habilidad) REFERENCES habilidad(nombre) ON UPDATE CASCADE ON DELETE CASCADE
);

-- Conexión entre dos usuarios (relación simétrica). Se guarda UNA fila por pareja,
-- con usuario_a < usuario_b (lo garantizan los triggers trg_conexion_canonica*).
CREATE TABLE conexion (
    usuario_a  VARCHAR(20) NOT NULL,
    usuario_b  VARCHAR(20) NOT NULL,
    desde      INTEGER     NOT NULL DEFAULT (YEAR(CURDATE())),
    PRIMARY KEY (usuario_a, usuario_b),
    CONSTRAINT fk_con_a FOREIGN KEY (usuario_a) REFERENCES usuario(id) ON DELETE CASCADE,
    CONSTRAINT fk_con_b FOREIGN KEY (usuario_b) REFERENCES usuario(id) ON DELETE CASCADE,
    INDEX ix_conexion_b (usuario_b)
);

CREATE TABLE trabaja_en (
    usuario_id VARCHAR(20) NOT NULL,
    empresa_id VARCHAR(20) NOT NULL,
    cargo      VARCHAR(80) NOT NULL DEFAULT '',
    PRIMARY KEY (usuario_id, empresa_id),
    CONSTRAINT fk_te_usuario FOREIGN KEY (usuario_id) REFERENCES usuario(id) ON DELETE CASCADE,
    CONSTRAINT fk_te_empresa FOREIGN KEY (empresa_id) REFERENCES empresa(id) ON DELETE CASCADE
);

CREATE TABLE participacion (
    usuario_id  VARCHAR(20) NOT NULL,
    proyecto_id VARCHAR(20) NOT NULL,
    PRIMARY KEY (usuario_id, proyecto_id),
    CONSTRAINT fk_pa_usuario  FOREIGN KEY (usuario_id)  REFERENCES usuario(id)  ON DELETE CASCADE,
    CONSTRAINT fk_pa_proyecto FOREIGN KEY (proyecto_id) REFERENCES proyecto(id) ON DELETE CASCADE
);

CREATE TABLE postulacion (
    usuario_id VARCHAR(20) NOT NULL,
    oferta_id  VARCHAR(20) NOT NULL,
    fecha      DATE        NOT NULL DEFAULT (CURDATE()),
    estado     VARCHAR(12) NOT NULL DEFAULT 'enviada'
               CHECK (estado IN ('enviada', 'en revision', 'aceptada', 'rechazada')),
    decidido   DATE,                                  -- lo llena el trigger al cambiar el estado
    avisada    BOOLEAN     NOT NULL DEFAULT FALSE,    -- ¿el artista ya vio la decisión?
    PRIMARY KEY (usuario_id, oferta_id),
    CONSTRAINT fk_po_usuario FOREIGN KEY (usuario_id) REFERENCES usuario(id) ON DELETE CASCADE,
    CONSTRAINT fk_po_oferta  FOREIGN KEY (oferta_id)  REFERENCES oferta(id)  ON DELETE CASCADE,
    INDEX ix_postulacion_oferta (oferta_id)
);

-- Solicitudes de conexión pendientes (portal del artista)
CREATE TABLE solicitud_conexion (
    id     VARCHAR(20) PRIMARY KEY,
    de     VARCHAR(20) NOT NULL,
    para   VARCHAR(20) NOT NULL,
    fecha  DATE        NOT NULL DEFAULT (CURDATE()),
    UNIQUE KEY uq_solicitud_par (de, para),
    CONSTRAINT fk_sc_de   FOREIGN KEY (de)   REFERENCES usuario(id) ON DELETE CASCADE,
    CONSTRAINT fk_sc_para FOREIGN KEY (para) REFERENCES usuario(id) ON DELETE CASCADE,
    INDEX ix_solicitud_para (para)
);

-- Chat entre usuarios conectados
CREATE TABLE mensaje (
    id     VARCHAR(20) PRIMARY KEY,
    de     VARCHAR(20) NOT NULL,
    para   VARCHAR(20) NOT NULL,
    texto  VARCHAR(500) NOT NULL,
    ts     BIGINT      NOT NULL DEFAULT (CAST(UNIX_TIMESTAMP(NOW(3)) * 1000 AS UNSIGNED)),  -- ms desde 1970
    leido  BOOLEAN     NOT NULL DEFAULT FALSE,
    CONSTRAINT fk_me_de   FOREIGN KEY (de)   REFERENCES usuario(id) ON DELETE CASCADE,
    CONSTRAINT fk_me_para FOREIGN KEY (para) REFERENCES usuario(id) ON DELETE CASCADE,
    INDEX ix_mensaje_par (de, para, ts),
    INDEX ix_mensaje_para (para, leido)
);

-- Bitácora de auditoría (la llenan los triggers mediante sp_registrar_auditoria)
CREATE TABLE auditoria (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    tabla       VARCHAR(40)  NOT NULL,
    operacion   VARCHAR(6)   NOT NULL,
    antes       JSON,
    despues     JSON,
    usuario_bd  VARCHAR(100) NOT NULL,
    fecha       TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX ix_auditoria_tabla_fecha (tabla, fecha DESC)
);

-- ---------------------------------------------------------------------
-- Fotos de los artistas y logos de las empresas (la imagen vive en la base: sobrevive con el volumen).
-- La API valida tipo (PNG/JPG/GIF/WEBP) y tamaño (<= 2 MB) antes de guardar.
-- ---------------------------------------------------------------------
CREATE TABLE foto_usuario (
    usuario_id  VARCHAR(20) PRIMARY KEY,
    tipo        VARCHAR(20) NOT NULL,                       -- tipo MIME: image/png, image/jpeg...
    datos       MEDIUMBLOB  NOT NULL,
    actualizada TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_fu_usuario FOREIGN KEY (usuario_id) REFERENCES usuario(id) ON DELETE CASCADE
);

CREATE TABLE logo_empresa (
    empresa_id  VARCHAR(20) PRIMARY KEY,
    tipo        VARCHAR(20) NOT NULL,
    datos       MEDIUMBLOB  NOT NULL,
    actualizada TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_le_empresa FOREIGN KEY (empresa_id) REFERENCES empresa(id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------
-- Notificaciones. Siempre involucran a UN artista y UNA empresa; `para` dice quién la recibe:
--   postulacion  (para empresa)  un artista se postuló / mostró interés en una oferta  [trigger]
--   invitacion   (para usuario)  la empresa invita a un artista a postularse           [sp_invitar_candidato]
--   decision     (para usuario)  la empresa aceptó o rechazó su postulación            [trigger]
-- ---------------------------------------------------------------------
CREATE TABLE notificacion (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    para        VARCHAR(7)   NOT NULL CHECK (para IN ('usuario', 'empresa')),
    tipo        VARCHAR(12)  NOT NULL CHECK (tipo IN ('postulacion', 'invitacion', 'decision')),
    usuario_id  VARCHAR(20)  NOT NULL,
    empresa_id  VARCHAR(20)  NOT NULL,
    oferta_id   VARCHAR(20),
    mensaje     VARCHAR(300) NOT NULL,
    fecha       TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    leida       BOOLEAN      NOT NULL DEFAULT FALSE,
    CONSTRAINT fk_no_usuario FOREIGN KEY (usuario_id) REFERENCES usuario(id) ON DELETE CASCADE,
    CONSTRAINT fk_no_empresa FOREIGN KEY (empresa_id) REFERENCES empresa(id) ON DELETE CASCADE,
    CONSTRAINT fk_no_oferta  FOREIGN KEY (oferta_id)  REFERENCES oferta(id)  ON DELETE CASCADE,
    INDEX ix_notif_usuario (usuario_id, para, leida),
    INDEX ix_notif_empresa (empresa_id, para, leida),
    INDEX ix_notif_oferta (oferta_id)
);

-- ===== 02_functions =====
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

-- ===== 03_procedures =====
SET NAMES utf8mb4;
-- =====================================================================
-- Red Musical - 03_procedures.sql
-- Procedimientos almacenados (MySQL 8). Cada CALL corre dentro de la transacción de la
-- conexión: la API trabaja con autocommit desactivado y hace ROLLBACK si algo falla
-- (SIGNAL o violación de restricción), así que no queda nada a medias.
--   sp_solicitar_conexion     envía una solicitud (o conecta si ya había una cruzada)
--   sp_responder_solicitud    acepta/rechaza una solicitud y crea la conexión
--   sp_guardar_habilidades    upsert de habilidades de un usuario (catálogo + nivel)
--   sp_publicar_oferta        crea la oferta y todos sus requisitos
--   sp_agregar_requisito      añade un requisito (creando la habilidad si no existe)
--   sp_decidir_postulacion    la empresa acepta/rechaza una postulación
--   sp_invitar_candidato      la empresa invita a un artista a postularse (notificación al artista)
-- Los errores de negocio usan SIGNAL SQLSTATE '45000' con un mensaje legible para el usuario.
-- Los procedimientos que devuelven datos terminan con un SELECT de una fila.
-- =====================================================================
DELIMITER $$

-- ---------------------------------------------------------------------
-- Solicitar conexión.  Devuelve p_resultado: 'enviada' | 'conectados'  y p_nombre
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_solicitar_conexion(IN p_de VARCHAR(20), IN p_para VARCHAR(20))
main: BEGIN
    DECLARE v_id     VARCHAR(20);
    DECLARE v_nombre VARCHAR(80) DEFAULT NULL;
    DECLARE v_msg    VARCHAR(128);

    SELECT u.nombre INTO v_nombre FROM usuario u WHERE u.id = p_para AND u.id <> p_de;
    IF v_nombre IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Esa persona no existe.';
    END IF;

    IF EXISTS (SELECT 1 FROM v_conexion_bi WHERE usuario = p_de AND contacto = p_para) THEN
        SET v_msg = LEFT(CONCAT('Ya estás conectado con ', v_nombre, '.'), 128);
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_msg;
    END IF;

    IF EXISTS (SELECT 1 FROM solicitud_conexion WHERE de = p_de AND para = p_para) THEN
        SET v_msg = LEFT(CONCAT('Ya le enviaste una solicitud a ', v_nombre, '. Espera a que la responda.'), 128);
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_msg;
    END IF;

    IF EXISTS (SELECT 1 FROM solicitud_conexion WHERE de = p_para AND para = p_de) THEN
        -- Esa persona ya te había enviado una solicitud: conectar de una vez
        INSERT INTO conexion (usuario_a, usuario_b) VALUES (p_para, p_de)
        ON DUPLICATE KEY UPDATE usuario_a = usuario_a;
        SELECT 'conectados' AS p_resultado, v_nombre AS p_nombre;
        LEAVE main;
    END IF;

    SET v_id = CONCAT('S', SUBSTRING(MD5(UUID()), 1, 6));
    INSERT INTO solicitud_conexion (id, de, para) VALUES (v_id, p_de, p_para);
    SELECT 'enviada' AS p_resultado, v_nombre AS p_nombre;
END$$

-- ---------------------------------------------------------------------
-- Responder una solicitud recibida (p_de = quien la envió, p_para = quien responde)
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_responder_solicitud(IN p_de VARCHAR(20), IN p_para VARCHAR(20), IN p_acepta BOOLEAN)
BEGIN
    DECLARE v_nombre VARCHAR(80) DEFAULT NULL;

    SELECT u.nombre INTO v_nombre
      FROM solicitud_conexion s JOIN usuario u ON u.id = s.de
     WHERE s.de = p_de AND s.para = p_para;
    IF v_nombre IS NULL THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Esa solicitud ya no existe (la persona la canceló o eliminó su cuenta).';
    END IF;

    IF p_acepta THEN
        -- el trigger trg_conexion_limpiar_solicitudes borra la solicitud al crear la conexión
        INSERT INTO conexion (usuario_a, usuario_b) VALUES (p_de, p_para)
        ON DUPLICATE KEY UPDATE usuario_a = usuario_a;
    END IF;
    DELETE FROM solicitud_conexion WHERE de = p_de AND para = p_para;
    SELECT v_nombre AS p_nombre;
END$$

-- ---------------------------------------------------------------------
-- Guardar varias habilidades de un usuario.  p_items = [{"h": "Bajo", "nivel": 4}, ...]
-- Crea en el catálogo las habilidades que no existan y actualiza el nivel de las que ya tiene.
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_guardar_habilidades(IN p_usuario VARCHAR(20), IN p_items JSON)
BEGIN
    DECLARE i       INT DEFAULT 0;
    DECLARE n       INT;
    DECLARE v_h     VARCHAR(40);
    DECLARE v_nivel INT;

    IF NOT EXISTS (SELECT 1 FROM usuario WHERE id = p_usuario) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Tu cuenta ya no existe.';
    END IF;

    SET n = COALESCE(JSON_LENGTH(p_items), 0);
    WHILE i < n DO
        SET v_h = TRIM(JSON_UNQUOTE(JSON_EXTRACT(p_items, CONCAT('$[', i, '].h'))));
        SET v_nivel = LEAST(5, GREATEST(1, COALESCE(
                          CAST(JSON_UNQUOTE(JSON_EXTRACT(p_items, CONCAT('$[', i, '].nivel'))) AS SIGNED), 3)));
        SET i = i + 1;
        IF v_h IS NOT NULL AND v_h <> '' THEN
            INSERT INTO habilidad (nombre) VALUES (v_h) ON DUPLICATE KEY UPDATE nombre = nombre;
            INSERT INTO usuario_habilidad (usuario_id, habilidad, nivel)
            VALUES (p_usuario, v_h, v_nivel) AS nuevo
            ON DUPLICATE KEY UPDATE nivel = nuevo.nivel;
        END IF;
    END WHILE;
END$$

-- ---------------------------------------------------------------------
-- Publicar una oferta con sus requisitos (todo o nada).  p_habilidades = ["Bajo", "Piano"] o NULL
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_publicar_oferta(
    IN p_empresa VARCHAR(20), IN p_id VARCHAR(20), IN p_titulo VARCHAR(100), IN p_tipo VARCHAR(15),
    IN p_descripcion VARCHAR(300), IN p_habilidades JSON)
BEGIN
    DECLARE i   INT DEFAULT 0;
    DECLARE n   INT;
    DECLARE v_h VARCHAR(40);

    IF NOT EXISTS (SELECT 1 FROM empresa WHERE id = p_empresa) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'La empresa ya no existe.';
    END IF;
    INSERT INTO oferta (id, empresa_id, titulo, tipo, descripcion)
    VALUES (p_id, p_empresa, p_titulo, p_tipo, p_descripcion);

    SET n = COALESCE(JSON_LENGTH(p_habilidades), 0);
    WHILE i < n DO
        SET v_h = TRIM(JSON_UNQUOTE(JSON_EXTRACT(p_habilidades, CONCAT('$[', i, ']'))));
        SET i = i + 1;
        IF v_h IS NOT NULL AND v_h <> '' THEN
            INSERT INTO habilidad (nombre) VALUES (v_h) ON DUPLICATE KEY UPDATE nombre = nombre;
            INSERT INTO oferta_requisito (oferta_id, habilidad) VALUES (p_id, v_h)
            ON DUPLICATE KEY UPDATE oferta_id = oferta_id;
        END IF;
    END WHILE;
END$$

-- ---------------------------------------------------------------------
-- Añadir un requisito a una oferta
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_agregar_requisito(IN p_oferta VARCHAR(20), IN p_habilidad VARCHAR(40))
BEGIN
    IF NOT EXISTS (SELECT 1 FROM oferta WHERE id = p_oferta) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Esa oferta ya no está disponible.';
    END IF;
    INSERT INTO habilidad (nombre) VALUES (p_habilidad) ON DUPLICATE KEY UPDATE nombre = nombre;
    INSERT INTO oferta_requisito (oferta_id, habilidad) VALUES (p_oferta, p_habilidad)
    ON DUPLICATE KEY UPDATE oferta_id = oferta_id;
END$$

-- ---------------------------------------------------------------------
-- La empresa decide sobre una postulación. Devuelve p_nombre y p_email del artista.
-- (El trigger trg_postulacion_decision rellena `decidido` y reinicia `avisada`.)
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_decidir_postulacion(
    IN p_empresa VARCHAR(20), IN p_oferta VARCHAR(20), IN p_usuario VARCHAR(20), IN p_estado VARCHAR(12))
BEGIN
    DECLARE v_nombre VARCHAR(80)  DEFAULT NULL;
    DECLARE v_email  VARCHAR(254) DEFAULT NULL;

    IF p_estado NOT IN ('enviada', 'aceptada', 'rechazada') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Estado no válido.';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM oferta WHERE id = p_oferta AND empresa_id = p_empresa) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Esa oferta no es de tu empresa.';
    END IF;
    -- (se comprueba antes de actualizar: ROW_COUNT() no cuenta filas sin cambios)
    IF NOT EXISTS (SELECT 1 FROM postulacion WHERE usuario_id = p_usuario AND oferta_id = p_oferta) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Esa solicitud ya no existe.';
    END IF;

    UPDATE postulacion SET estado = p_estado
     WHERE usuario_id = p_usuario AND oferta_id = p_oferta;

    SELECT u.nombre, u.email INTO v_nombre, v_email FROM usuario u WHERE u.id = p_usuario;
    SELECT v_nombre AS p_nombre, v_email AS p_email;
END$$

-- ---------------------------------------------------------------------
-- La empresa invita a un artista a postularse a una de sus ofertas.
-- Crea la notificación para el artista. Devuelve p_nombre del artista.
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_invitar_candidato(IN p_empresa VARCHAR(20), IN p_oferta VARCHAR(20), IN p_usuario VARCHAR(20))
BEGIN
    DECLARE v_nombre  VARCHAR(80)  DEFAULT NULL;
    DECLARE v_titulo  VARCHAR(100) DEFAULT NULL;
    DECLARE v_empresa VARCHAR(80)  DEFAULT NULL;

    SELECT o.titulo, e.nombre INTO v_titulo, v_empresa
      FROM oferta o JOIN empresa e ON e.id = o.empresa_id
     WHERE o.id = p_oferta AND o.empresa_id = p_empresa;
    IF v_titulo IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Esa oferta no es de tu empresa.';
    END IF;

    SELECT nombre INTO v_nombre FROM usuario WHERE id = p_usuario;
    IF v_nombre IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Esa persona ya no existe.';
    END IF;

    IF EXISTS (SELECT 1 FROM postulacion WHERE usuario_id = p_usuario AND oferta_id = p_oferta) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Esa persona ya se postuló a esta oferta.';
    END IF;
    IF EXISTS (SELECT 1 FROM notificacion WHERE para = 'usuario' AND tipo = 'invitacion'
                  AND usuario_id = p_usuario AND oferta_id = p_oferta) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Ya invitaste a esta persona a esta oferta.';
    END IF;

    INSERT INTO notificacion (para, tipo, usuario_id, empresa_id, oferta_id, mensaje)
    VALUES ('usuario', 'invitacion', p_usuario, p_empresa, p_oferta,
            LEFT(CONCAT(v_empresa, ' te invita a postularte a «', v_titulo, '».'), 300));
    SELECT v_nombre AS p_nombre;
END$$

DELIMITER ;

-- ===== 04_views =====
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

-- ===== 05_triggers =====
SET NAMES utf8mb4;
-- =====================================================================
-- Red Musical - 05_triggers.sql  (MySQL 8)
-- Triggers (cada uno con un propósito concreto):
--   trg_conexion_canonica(_upd)      VALIDACIÓN: una conexión es simétrica -> una sola fila (a < b), sin auto-conexión
--   trg_conexion_limpiar_solicitudes ACTUALIZACIÓN AUTOMÁTICA: al conectarse, borra las solicitudes pendientes
--   trg_solicitud_validar            VALIDACIÓN: nadie se envía una solicitud a sí mismo
--   trg_postulacion_decision         ACTUALIZACIÓN AUTOMÁTICA: al cambiar el estado fija la fecha de decisión y reinicia el aviso
--   trg_mensaje_validar              VALIDACIÓN: el chat solo existe entre conectados y el texto tiene 1-500 caracteres
--   trg_postulacion_notificar_ins    NOTIFICACIÓN: un artista se postula -> aviso para la empresa
--   trg_postulacion_notificar_upd    NOTIFICACIÓN: la empresa acepta/rechaza -> aviso para el artista
--   trg_aud_<tabla>_ins/_upd/_del    AUDITORÍA: bitácora de altas/cambios/bajas en usuario, oferta y postulacion
-- MySQL no permite un trigger para varios eventos (se crea uno por evento) ni uno genérico para
-- varias tablas (cada uno arma su JSON y llama a sp_registrar_auditoria).
-- Importante: en MySQL las acciones en cascada (ON DELETE CASCADE) NO activan triggers.
-- =====================================================================
DELIMITER $$

-- ---------------------------------------------------------------------
-- 1) Conexión canónica (BEFORE INSERT / BEFORE UPDATE)
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_conexion_canonica
BEFORE INSERT ON conexion
FOR EACH ROW
BEGIN
    DECLARE tmp VARCHAR(20);
    IF NEW.usuario_a = NEW.usuario_b THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'No puedes conectar a un usuario consigo mismo: elige dos usuarios distintos.';
    END IF;
    IF NEW.usuario_a > NEW.usuario_b THEN        -- se guarda siempre (menor, mayor)
        SET tmp = NEW.usuario_a;
        SET NEW.usuario_a = NEW.usuario_b;
        SET NEW.usuario_b = tmp;
    END IF;
END$$

CREATE TRIGGER trg_conexion_canonica_upd
BEFORE UPDATE ON conexion
FOR EACH ROW
BEGIN
    DECLARE tmp VARCHAR(20);
    IF NEW.usuario_a = NEW.usuario_b THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'No puedes conectar a un usuario consigo mismo: elige dos usuarios distintos.';
    END IF;
    IF NEW.usuario_a > NEW.usuario_b THEN
        SET tmp = NEW.usuario_a;
        SET NEW.usuario_a = NEW.usuario_b;
        SET NEW.usuario_b = tmp;
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 2) Al crearse una conexión, las solicitudes pendientes entre ambos ya no tienen sentido
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_conexion_limpiar_solicitudes
AFTER INSERT ON conexion
FOR EACH ROW
BEGIN
    DELETE FROM solicitud_conexion
     WHERE (de = NEW.usuario_a AND para = NEW.usuario_b)
        OR (de = NEW.usuario_b AND para = NEW.usuario_a);
END$$

-- ---------------------------------------------------------------------
-- 2b) Una solicitud no puede ser de una persona hacia sí misma (en otros motores es un CHECK)
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_solicitud_validar
BEFORE INSERT ON solicitud_conexion
FOR EACH ROW
BEGIN
    IF NEW.de = NEW.para THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'No puedes enviarte una solicitud a ti mismo.';
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 3) Decisión sobre una postulación (BEFORE UPDATE)
--    Solo actúa cuando el estado realmente cambia (marcar "avisada" no la reinicia).
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_postulacion_decision
BEFORE UPDATE ON postulacion
FOR EACH ROW
BEGIN
    IF NOT (NEW.estado <=> OLD.estado) THEN
        SET NEW.decidido = CURDATE();
        SET NEW.avisada  = FALSE;
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 4) Validación de mensajes de chat (BEFORE INSERT)
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_mensaje_validar
BEFORE INSERT ON mensaje
FOR EACH ROW
BEGIN
    DECLARE v_msg VARCHAR(128);
    SET NEW.texto = TRIM(NEW.texto);
    IF NEW.texto = '' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Escribe un mensaje antes de enviar.';
    END IF;
    IF CHAR_LENGTH(NEW.texto) > 500 THEN
        SET v_msg = CONCAT('El mensaje es muy largo (', CHAR_LENGTH(NEW.texto), ' caracteres): el máximo es 500.');
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_msg;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM conexion
                    WHERE usuario_a = LEAST(NEW.de, NEW.para)
                      AND usuario_b = GREATEST(NEW.de, NEW.para)) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Solo puedes chatear con personas con las que ya estás conectado.';
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 4b) Notificaciones automáticas por postulación (no se crean si @notificaciones_off = 1,
--     variable de sesión que usa 06_seed.sql para la carga inicial)
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_postulacion_notificar_ins
AFTER INSERT ON postulacion
FOR EACH ROW
BEGIN
    DECLARE v_usuario VARCHAR(80)  DEFAULT NULL;
    DECLARE v_titulo  VARCHAR(100) DEFAULT NULL;
    DECLARE v_empresa VARCHAR(20)  DEFAULT NULL;
    IF COALESCE(@notificaciones_off, 0) = 0 THEN
        SELECT nombre INTO v_usuario FROM usuario WHERE id = NEW.usuario_id;
        SELECT titulo, empresa_id INTO v_titulo, v_empresa FROM oferta WHERE id = NEW.oferta_id;
        INSERT INTO notificacion (para, tipo, usuario_id, empresa_id, oferta_id, mensaje)
        VALUES ('empresa', 'postulacion', NEW.usuario_id, v_empresa, NEW.oferta_id,
                LEFT(CONCAT(v_usuario, ' está interesado/a en tu oferta «', v_titulo, '».'), 300));
    END IF;
END$$

CREATE TRIGGER trg_postulacion_notificar_upd
AFTER UPDATE ON postulacion
FOR EACH ROW
BEGIN
    DECLARE v_titulo  VARCHAR(100) DEFAULT NULL;
    DECLARE v_empresa VARCHAR(20)  DEFAULT NULL;
    DECLARE v_nombre  VARCHAR(80)  DEFAULT NULL;
    IF COALESCE(@notificaciones_off, 0) = 0
       AND NOT (NEW.estado <=> OLD.estado) AND NEW.estado IN ('aceptada', 'rechazada') THEN
        SELECT o.titulo, o.empresa_id, e.nombre INTO v_titulo, v_empresa, v_nombre
          FROM oferta o JOIN empresa e ON e.id = o.empresa_id WHERE o.id = NEW.oferta_id;
        INSERT INTO notificacion (para, tipo, usuario_id, empresa_id, oferta_id, mensaje)
        VALUES ('usuario', 'decision', NEW.usuario_id, v_empresa, NEW.oferta_id,
                LEFT(CONCAT(v_nombre, IF(NEW.estado = 'aceptada', ' aceptó', ' rechazó'),
                            ' tu postulación a «', v_titulo, '».'), 300));
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 5) Auditoría. sp_registrar_auditoria escribe en la bitácora; los triggers le pasan el antes y el
--    después como JSON (nunca incluyen pwd_hash). Si la variable de sesión @auditoria_off = 1
--    (la usa 06_seed.sql) no se registra nada.
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_registrar_auditoria(IN p_tabla VARCHAR(40), IN p_op VARCHAR(6),
                                        IN p_antes JSON, IN p_despues JSON)
BEGIN
    IF COALESCE(@auditoria_off, 0) = 0 THEN
        INSERT INTO auditoria (tabla, operacion, antes, despues, usuario_bd)
        VALUES (p_tabla, p_op, p_antes, p_despues, CURRENT_USER());
    END IF;
END$$

-- usuario ------------------------------------------------------------
CREATE TRIGGER trg_aud_usuario_ins AFTER INSERT ON usuario FOR EACH ROW
BEGIN
    CALL sp_registrar_auditoria('usuario', 'INSERT', NULL,
        JSON_OBJECT('id', NEW.id, 'nombre', NEW.nombre, 'rol', NEW.rol, 'ciudad', NEW.ciudad, 'email', NEW.email));
END$$

CREATE TRIGGER trg_aud_usuario_upd AFTER UPDATE ON usuario FOR EACH ROW
BEGIN
    CALL sp_registrar_auditoria('usuario', 'UPDATE',
        JSON_OBJECT('id', OLD.id, 'nombre', OLD.nombre, 'rol', OLD.rol, 'ciudad', OLD.ciudad, 'email', OLD.email),
        JSON_OBJECT('id', NEW.id, 'nombre', NEW.nombre, 'rol', NEW.rol, 'ciudad', NEW.ciudad, 'email', NEW.email));
END$$

CREATE TRIGGER trg_aud_usuario_del AFTER DELETE ON usuario FOR EACH ROW
BEGIN
    CALL sp_registrar_auditoria('usuario', 'DELETE',
        JSON_OBJECT('id', OLD.id, 'nombre', OLD.nombre, 'rol', OLD.rol, 'ciudad', OLD.ciudad, 'email', OLD.email),
        NULL);
END$$

-- oferta -------------------------------------------------------------
CREATE TRIGGER trg_aud_oferta_ins AFTER INSERT ON oferta FOR EACH ROW
BEGIN
    CALL sp_registrar_auditoria('oferta', 'INSERT', NULL,
        JSON_OBJECT('id', NEW.id, 'empresa_id', NEW.empresa_id, 'titulo', NEW.titulo,
                    'tipo', NEW.tipo, 'descripcion', NEW.descripcion));
END$$

CREATE TRIGGER trg_aud_oferta_upd AFTER UPDATE ON oferta FOR EACH ROW
BEGIN
    CALL sp_registrar_auditoria('oferta', 'UPDATE',
        JSON_OBJECT('id', OLD.id, 'empresa_id', OLD.empresa_id, 'titulo', OLD.titulo,
                    'tipo', OLD.tipo, 'descripcion', OLD.descripcion),
        JSON_OBJECT('id', NEW.id, 'empresa_id', NEW.empresa_id, 'titulo', NEW.titulo,
                    'tipo', NEW.tipo, 'descripcion', NEW.descripcion));
END$$

CREATE TRIGGER trg_aud_oferta_del AFTER DELETE ON oferta FOR EACH ROW
BEGIN
    CALL sp_registrar_auditoria('oferta', 'DELETE',
        JSON_OBJECT('id', OLD.id, 'empresa_id', OLD.empresa_id, 'titulo', OLD.titulo,
                    'tipo', OLD.tipo, 'descripcion', OLD.descripcion),
        NULL);
END$$

-- postulacion --------------------------------------------------------
CREATE TRIGGER trg_aud_postulacion_ins AFTER INSERT ON postulacion FOR EACH ROW
BEGIN
    CALL sp_registrar_auditoria('postulacion', 'INSERT', NULL,
        JSON_OBJECT('usuario_id', NEW.usuario_id, 'oferta_id', NEW.oferta_id, 'fecha', NEW.fecha,
                    'estado', NEW.estado, 'decidido', NEW.decidido, 'avisada', NEW.avisada = 1));
END$$

CREATE TRIGGER trg_aud_postulacion_upd AFTER UPDATE ON postulacion FOR EACH ROW
BEGIN
    CALL sp_registrar_auditoria('postulacion', 'UPDATE',
        JSON_OBJECT('usuario_id', OLD.usuario_id, 'oferta_id', OLD.oferta_id, 'fecha', OLD.fecha,
                    'estado', OLD.estado, 'decidido', OLD.decidido, 'avisada', OLD.avisada = 1),
        JSON_OBJECT('usuario_id', NEW.usuario_id, 'oferta_id', NEW.oferta_id, 'fecha', NEW.fecha,
                    'estado', NEW.estado, 'decidido', NEW.decidido, 'avisada', NEW.avisada = 1));
END$$

CREATE TRIGGER trg_aud_postulacion_del AFTER DELETE ON postulacion FOR EACH ROW
BEGIN
    CALL sp_registrar_auditoria('postulacion', 'DELETE',
        JSON_OBJECT('usuario_id', OLD.usuario_id, 'oferta_id', OLD.oferta_id, 'fecha', OLD.fecha,
                    'estado', OLD.estado, 'decidido', OLD.decidido, 'avisada', OLD.avisada = 1),
        NULL);
END$$

DELIMITER ;

-- ===== 06_seed =====
-- =====================================================================
-- Red Musical - 06_seed.sql  (GENERADO por sql/poblar_datos.py - semilla 2026)
-- Datos de prueba representativos. Idempotente: se puede ejecutar varias veces.
-- Las cuentas de los usuarios de prueba NO tienen contraseña: la primera que
-- escriban al ingresar queda guardada.  Panel Admin: clave ADMIN_PASSWORD.
-- =====================================================================
SET NAMES utf8mb4;
START TRANSACTION;

-- No llenar la bitácora de auditoría con la carga inicial (sp_registrar_auditoria lee esta variable)
SET @auditoria_off = 1;
SET @notificaciones_off = 1;      -- la carga inicial no genera notificaciones

INSERT INTO habilidad (nombre, categoria) VALUES
    ('Ableton Live', 'tecnica'),
    ('Mezcla', 'tecnica'),
    ('Composicion', 'tecnica'),
    ('Guitarra', 'instrumento'),
    ('Canto', 'instrumento'),
    ('DJing', 'tecnica'),
    ('Masterizacion', 'tecnica'),
    ('FL Studio', 'tecnica'),
    ('Bajo', 'instrumento'),
    ('Bateria', 'instrumento'),
    ('Piano', 'instrumento'),
    ('Violin', 'instrumento'),
    ('Saxofon', 'instrumento'),
    ('Produccion', 'tecnica'),
    ('Edicion de audio', 'tecnica'),
    ('Letras', 'tecnica'),
    ('Arreglos', 'tecnica'),
    ('Sonido en vivo', 'tecnica'),
    ('Marketing musical', 'gestion'),
    ('Gestion de artistas', 'gestion')
ON DUPLICATE KEY UPDATE nombre = nombre;

INSERT INTO empresa (id, nombre, tipo, ciudad) VALUES
    ('E1', 'Sonido Caribe Club', 'otro', 'Barranquilla'),
    ('E2', 'Estudio Magdalena', 'estudio', 'Barranquilla'),
    ('E3', 'Cartagena Jazz Fest', 'festival', 'Cartagena'),
    ('E4', 'Capital Sound Records', 'label', 'Bogota'),
    ('E5', 'Disco Mar Records', 'label', 'Barranquilla'),
    ('E6', 'Estudio Costa Sonora', 'estudio', 'Santa Marta'),
    ('E7', 'Bogota Live Sessions', 'estudio', 'Bogota'),
    ('E8', 'Medellin Sound Lab', 'estudio', 'Medellin'),
    ('E9', 'Cali Salsa Records', 'label', 'Cali'),
    ('E10', 'Festival Cumbia Viva', 'festival', 'Cartagena')
ON DUPLICATE KEY UPDATE id = id;

INSERT INTO usuario (id, nombre, rol, ciudad, email) VALUES
    ('U1', 'Andrea Molina', 'Productora', 'Barranquilla', 'andrea.molina@mail.com'),
    ('U2', 'Luis Pertuz', 'Guitarrista', 'Barranquilla', 'luis.pertuz@mail.com'),
    ('U3', 'Sofia Lara', 'Cantante', 'Cartagena', 'sofia.lara@mail.com'),
    ('U4', 'Mateo Vargas', 'DJ', 'Bogota', 'mateo.vargas@mail.com'),
    ('U5', 'Ricardo Solano', 'Ingeniero de sonido', 'Barranquilla', 'ricardo.solano@mail.com'),
    ('U6', 'Gabriela Nieto', 'Productora', 'Bogota', 'gabriela.nieto@mail.com'),
    ('U7', 'Camilo Sierra', 'Compositor', 'Cartagena', 'camilo.sierra@mail.com'),
    ('U8', 'Daniel Ruiz', 'DJ', 'Barranquilla', 'daniel.ruiz@mail.com'),
    ('U9', 'Camila Torres', 'Cantante', 'Barranquilla', 'camila.torres@mail.com'),
    ('U10', 'Sebastian Rios', 'Productor', 'Barranquilla', 'sebastian.rios@mail.com'),
    ('U11', 'Isabella Charris', 'Pianista', 'Barranquilla', 'isabella.charris@mail.com'),
    ('U12', 'Nicolas Barros', 'Baterista', 'Barranquilla', 'nicolas.barros@mail.com'),
    ('U13', 'Mariana Pacheco', 'Compositora', 'Barranquilla', 'mariana.pacheco@mail.com'),
    ('U14', 'Andres Noriega', 'Bajista', 'Barranquilla', 'andres.noriega@mail.com'),
    ('U15', 'Luisa Fernandez', 'Manager', 'Barranquilla', 'luisa.fernandez@mail.com'),
    ('U16', 'Jorge Palacio', 'DJ', 'Barranquilla', 'jorge.palacio@mail.com'),
    ('U17', 'Santiago Herrera', 'Guitarrista', 'Cartagena', 'santiago.herrera@mail.com'),
    ('U18', 'Valeria Mendoza', 'Cantante', 'Cartagena', 'valeria.mendoza@mail.com'),
    ('U19', 'Felipe Arrieta', 'Otro', 'Cartagena', 'felipe.arrieta@mail.com'),
    ('U20', 'Natalia Gomez', 'Productora', 'Cartagena', 'natalia.gomez@mail.com'),
    ('U21', 'Daniel Castillo', 'Baterista', 'Cartagena', 'daniel.castillo@mail.com'),
    ('U22', 'Paula Ospino', 'Pianista', 'Cartagena', 'paula.ospino@mail.com'),
    ('U23', 'Esteban Vergara', 'Bajista', 'Santa Marta', 'esteban.vergara@mail.com'),
    ('U24', 'Juliana Cantillo', 'Ingeniera de sonido', 'Santa Marta', 'juliana.cantillo@mail.com'),
    ('U25', 'Mauricio Duarte', 'Productor', 'Bogota', 'mauricio.duarte@mail.com'),
    ('U26', 'Sara Villamizar', 'Cantante', 'Bogota', 'sara.villamizar@mail.com'),
    ('U27', 'Tomas Pardo', 'DJ', 'Bogota', 'tomas.pardo@mail.com'),
    ('U28', 'Laura Beltran', 'Compositora', 'Bogota', 'laura.beltran@mail.com'),
    ('U29', 'Camilo Rojas', 'Guitarrista', 'Bogota', 'camilo.rojas@mail.com'),
    ('U30', 'Alejandra Cruz', 'Manager', 'Bogota', 'alejandra.cruz@mail.com'),
    ('U31', 'David Salamanca', 'Bajista', 'Bogota', 'david.salamanca@mail.com'),
    ('U32', 'Simon Zapata', 'Productor', 'Medellin', 'simon.zapata@mail.com'),
    ('U33', 'Manuela Restrepo', 'Cantante', 'Medellin', 'manuela.restrepo@mail.com'),
    ('U34', 'Juan Pablo Ochoa', 'Guitarrista', 'Medellin', 'juan.pablo.ochoa@mail.com'),
    ('U35', 'Catalina Uribe', 'Pianista', 'Medellin', 'catalina.uribe@mail.com'),
    ('U36', 'Emmanuel Londono', 'Baterista', 'Medellin', 'emmanuel.londono@mail.com'),
    ('U37', 'Karen Caicedo', 'Cantante', 'Cali', 'karen.caicedo@mail.com'),
    ('U38', 'Brayan Mosquera', 'DJ', 'Cali', 'brayan.mosquera@mail.com'),
    ('U39', 'Daniela Lenis', 'Productora', 'Cali', 'daniela.lenis@mail.com'),
    ('U40', 'Oscar Banguera', 'Otro', 'Cali', 'oscar.banguera@mail.com')
ON DUPLICATE KEY UPDATE id = id;

INSERT INTO proyecto (id, nombre, tipo, anio) VALUES
    ('P1', 'Single Ritmo Caribe', 'single', 2026),
    ('P2', 'EP Madrugada', 'EP', 2026),
    ('P3', 'Album Raices', 'album', 2026),
    ('P4', 'Single Brisa Caribe', 'single', 2026),
    ('P5', 'EP Noches de Neon', 'EP', 2026),
    ('P6', 'Album Cumbia Futurista', 'album', 2026),
    ('P7', 'Single Rio Abajo', 'single', 2026),
    ('P8', 'EP Sonidos del Magdalena', 'EP', 2026),
    ('P9', 'Album Cafe y Vinilo', 'album', 2026),
    ('P10', 'Single Marea Roja', 'single', 2026),
    ('P11', 'EP Latidos de Ciudad', 'EP', 2026),
    ('P12', 'Album Salsa Digital', 'album', 2026)
ON DUPLICATE KEY UPDATE id = id;

INSERT INTO oferta (id, empresa_id, titulo, tipo) VALUES
    ('O1', 'E2', 'Productor para EP de pop', 'sesion'),
    ('O2', 'E1', 'DJ para evento corporativo', 'concierto'),
    ('O3', 'E4', 'Mezcla y masterizacion de album', 'sesion'),
    ('O4', 'E3', 'Guitarrista y cantante para banda', 'colaboracion'),
    ('O5', 'E5', 'Productor para album de cumbia', 'sesion'),
    ('O6', 'E10', 'Ingeniero de sonido para festival', 'concierto'),
    ('O7', 'E4', 'Baterista para gira nacional', 'concierto'),
    ('O8', 'E6', 'Bajista para sesion de estudio', 'sesion'),
    ('O9', 'E9', 'Pianista para disco de salsa', 'sesion'),
    ('O10', 'E7', 'Cantante para jingle publicitario', 'colaboracion'),
    ('O11', 'E1', 'DJ residente para club', 'concierto'),
    ('O12', 'E8', 'Compositor para banda sonora', 'colaboracion'),
    ('O13', 'E5', 'Manager de artistas emergentes', 'colaboracion'),
    ('O14', 'E2', 'Editor de audio para podcast musical', 'sesion'),
    ('O15', 'E3', 'Violinista para cuarteto de cuerdas', 'concierto'),
    ('O16', 'E10', 'Saxofonista para festival de jazz', 'concierto')
ON DUPLICATE KEY UPDATE id = id;

INSERT INTO oferta_requisito (oferta_id, habilidad) VALUES
    ('O1', 'Ableton Live'),
    ('O1', 'Composicion'),
    ('O2', 'DJing'),
    ('O2', 'Ableton Live'),
    ('O3', 'Mezcla'),
    ('O3', 'Masterizacion'),
    ('O4', 'Guitarra'),
    ('O4', 'Canto'),
    ('O5', 'Produccion'),
    ('O5', 'FL Studio'),
    ('O6', 'Sonido en vivo'),
    ('O6', 'Mezcla'),
    ('O7', 'Bateria'),
    ('O8', 'Bajo'),
    ('O8', 'Arreglos'),
    ('O9', 'Piano'),
    ('O9', 'Arreglos'),
    ('O10', 'Canto'),
    ('O10', 'Letras'),
    ('O11', 'DJing'),
    ('O11', 'Ableton Live'),
    ('O12', 'Composicion'),
    ('O12', 'Piano'),
    ('O13', 'Gestion de artistas'),
    ('O13', 'Marketing musical'),
    ('O14', 'Edicion de audio'),
    ('O14', 'Mezcla'),
    ('O15', 'Violin'),
    ('O16', 'Saxofon')
ON DUPLICATE KEY UPDATE oferta_id = oferta_id;

INSERT INTO usuario_habilidad (usuario_id, habilidad, nivel) VALUES
    ('U1', 'Ableton Live', 5),
    ('U1', 'Mezcla', 4),
    ('U1', 'Composicion', 5),
    ('U2', 'Guitarra', 5),
    ('U2', 'Composicion', 4),
    ('U3', 'Canto', 5),
    ('U3', 'Composicion', 4),
    ('U4', 'DJing', 5),
    ('U4', 'Ableton Live', 4),
    ('U5', 'Mezcla', 5),
    ('U5', 'Masterizacion', 4),
    ('U5', 'Ableton Live', 5),
    ('U6', 'FL Studio', 5),
    ('U6', 'Mezcla', 4),
    ('U6', 'Ableton Live', 5),
    ('U7', 'Composicion', 5),
    ('U7', 'Guitarra', 4),
    ('U7', 'Canto', 5),
    ('U8', 'DJing', 5),
    ('U8', 'FL Studio', 4),
    ('U9', 'Letras', 4),
    ('U9', 'Canto', 5),
    ('U10', 'Mezcla', 4),
    ('U10', 'Arreglos', 2),
    ('U10', 'Produccion', 4),
    ('U10', 'FL Studio', 2),
    ('U11', 'Composicion', 5),
    ('U11', 'Arreglos', 4),
    ('U11', 'Piano', 4),
    ('U12', 'Arreglos', 4),
    ('U12', 'Bateria', 4),
    ('U13', 'Piano', 5),
    ('U13', 'Letras', 2),
    ('U13', 'Composicion', 4),
    ('U14', 'Bajo', 5),
    ('U14', 'Arreglos', 2),
    ('U15', 'Marketing musical', 5),
    ('U15', 'Gestion de artistas', 5),
    ('U16', 'FL Studio', 4),
    ('U16', 'DJing', 2),
    ('U17', 'Arreglos', 5),
    ('U17', 'Composicion', 3),
    ('U18', 'Composicion', 5),
    ('U18', 'Letras', 4),
    ('U19', 'Violin', 5),
    ('U19', 'Arreglos', 4),
    ('U19', 'Saxofon', 2),
    ('U20', 'Mezcla', 5),
    ('U20', 'FL Studio', 5),
    ('U20', 'Produccion', 5),
    ('U20', 'Ableton Live', 5),
    ('U21', 'Arreglos', 5),
    ('U21', 'Bateria', 2),
    ('U22', 'Piano', 4),
    ('U22', 'Arreglos', 4),
    ('U22', 'Composicion', 5),
    ('U23', 'Arreglos', 5),
    ('U23', 'Bajo', 2),
    ('U24', 'Mezcla', 4),
    ('U24', 'Sonido en vivo', 2),
    ('U24', 'Edicion de audio', 4),
    ('U24', 'Masterizacion', 4),
    ('U25', 'Arreglos', 4),
    ('U25', 'Mezcla', 5),
    ('U25', 'FL Studio', 3),
    ('U25', 'Produccion', 4),
    ('U26', 'Composicion', 5),
    ('U26', 'Letras', 5),
    ('U27', 'Ableton Live', 4),
    ('U27', 'DJing', 5),
    ('U28', 'Piano', 5),
    ('U28', 'Arreglos', 2),
    ('U29', 'Arreglos', 5),
    ('U29', 'Composicion', 2),
    ('U29', 'Guitarra', 5),
    ('U30', 'Gestion de artistas', 4),
    ('U30', 'Marketing musical', 5),
    ('U31', 'Bajo', 5),
    ('U31', 'Arreglos', 2),
    ('U32', 'Arreglos', 5),
    ('U32', 'Produccion', 3),
    ('U33', 'Composicion', 4),
    ('U33', 'Canto', 3),
    ('U34', 'Composicion', 5),
    ('U34', 'Arreglos', 5),
    ('U35', 'Arreglos', 4),
    ('U35', 'Piano', 4),
    ('U35', 'Composicion', 5),
    ('U36', 'Arreglos', 4),
    ('U36', 'Bateria', 4),
    ('U37', 'Composicion', 4),
    ('U37', 'Letras', 3),
    ('U38', 'FL Studio', 4),
    ('U38', 'Ableton Live', 2),
    ('U38', 'DJing', 4),
    ('U39', 'Arreglos', 5),
    ('U39', 'Ableton Live', 3),
    ('U39', 'Produccion', 4),
    ('U40', 'Violin', 5),
    ('U40', 'Saxofon', 3)
ON DUPLICATE KEY UPDATE usuario_id = usuario_id;

INSERT INTO trabaja_en (usuario_id, empresa_id, cargo) VALUES
    ('U5', 'E2', 'Ingeniero'),
    ('U8', 'E1', 'DJ residente'),
    ('U6', 'E4', 'Productora'),
    ('U10', 'E5', 'Productor'),
    ('U12', 'E5', 'Baterista de sesion'),
    ('U13', 'E2', 'Compositora'),
    ('U14', 'E5', 'Bajista de sesion'),
    ('U15', 'E2', 'Manager'),
    ('U17', 'E3', 'Guitarrista de sesion'),
    ('U18', 'E10', 'Artista'),
    ('U19', 'E10', 'Musico de sesion'),
    ('U20', 'E3', 'Productora'),
    ('U21', 'E10', 'Baterista de sesion'),
    ('U22', 'E3', 'Pianista'),
    ('U23', 'E6', 'Bajista de sesion'),
    ('U24', 'E6', 'Ingeniera'),
    ('U25', 'E4', 'Productor'),
    ('U28', 'E7', 'Compositora'),
    ('U30', 'E7', 'Manager'),
    ('U31', 'E4', 'Bajista de sesion'),
    ('U32', 'E8', 'Productor'),
    ('U35', 'E8', 'Pianista'),
    ('U36', 'E8', 'Baterista de sesion'),
    ('U37', 'E9', 'Artista'),
    ('U39', 'E9', 'Productora'),
    ('U40', 'E9', 'Musico de sesion')
ON DUPLICATE KEY UPDATE usuario_id = usuario_id;

INSERT INTO participacion (usuario_id, proyecto_id) VALUES
    ('U1', 'P1'),
    ('U2', 'P1'),
    ('U5', 'P1'),
    ('U3', 'P2'),
    ('U7', 'P2'),
    ('U4', 'P3'),
    ('U6', 'P3'),
    ('U8', 'P3'),
    ('U1', 'P3'),
    ('U38', 'P4'),
    ('U39', 'P4'),
    ('U35', 'P4'),
    ('U37', 'P4'),
    ('U33', 'P4'),
    ('U25', 'P5'),
    ('U29', 'P5'),
    ('U6', 'P5'),
    ('U33', 'P5'),
    ('U34', 'P6'),
    ('U35', 'P6'),
    ('U40', 'P6'),
    ('U33', 'P6'),
    ('U38', 'P6'),
    ('U4', 'P6'),
    ('U21', 'P7'),
    ('U7', 'P7'),
    ('U20', 'P7'),
    ('U18', 'P7'),
    ('U14', 'P8'),
    ('U15', 'P8'),
    ('U2', 'P8'),
    ('U9', 'P8'),
    ('U19', 'P9'),
    ('U7', 'P9'),
    ('U24', 'P9'),
    ('U22', 'P9'),
    ('U8', 'P10'),
    ('U12', 'P10'),
    ('U13', 'P10'),
    ('U10', 'P10'),
    ('U5', 'P10'),
    ('U19', 'P10'),
    ('U6', 'P11'),
    ('U29', 'P11'),
    ('U25', 'P11'),
    ('U27', 'P11'),
    ('U26', 'P11'),
    ('U20', 'P12'),
    ('U22', 'P12'),
    ('U7', 'P12')
ON DUPLICATE KEY UPDATE usuario_id = usuario_id;

INSERT INTO conexion (usuario_a, usuario_b, desde) VALUES
    ('U1', 'U10', 2025),
    ('U1', 'U11', 2024),
    ('U1', 'U12', 2023),
    ('U1', 'U13', 2024),
    ('U1', 'U16', 2025),
    ('U1', 'U17', 2025),
    ('U1', 'U19', 2026),
    ('U1', 'U9', 2023),
    ('U10', 'U11', 2024),
    ('U10', 'U12', 2025),
    ('U11', 'U14', 2023),
    ('U11', 'U16', 2026),
    ('U12', 'U13', 2023),
    ('U12', 'U14', 2025),
    ('U12', 'U15', 2025),
    ('U12', 'U16', 2026),
    ('U12', 'U20', 2025),
    ('U12', 'U30', 2024),
    ('U13', 'U14', 2024),
    ('U13', 'U16', 2026),
    ('U14', 'U15', 2025),
    ('U14', 'U25', 2023),
    ('U15', 'U34', 2025),
    ('U17', 'U18', 2026),
    ('U17', 'U20', 2025),
    ('U17', 'U21', 2026),
    ('U17', 'U22', 2025),
    ('U17', 'U23', 2024),
    ('U17', 'U24', 2026),
    ('U17', 'U29', 2024),
    ('U18', 'U20', 2025),
    ('U18', 'U21', 2025),
    ('U18', 'U22', 2025),
    ('U18', 'U23', 2025),
    ('U19', 'U31', 2023),
    ('U2', 'U11', 2024),
    ('U2', 'U13', 2023),
    ('U2', 'U16', 2024),
    ('U2', 'U26', 2025),
    ('U2', 'U5', 2025),
    ('U2', 'U6', 2023),
    ('U2', 'U8', 2025),
    ('U20', 'U21', 2026),
    ('U20', 'U22', 2026),
    ('U20', 'U23', 2026),
    ('U20', 'U27', 2026),
    ('U21', 'U23', 2023),
    ('U21', 'U34', 2025),
    ('U22', 'U23', 2026),
    ('U23', 'U24', 2026),
    ('U23', 'U40', 2025),
    ('U25', 'U27', 2026),
    ('U25', 'U28', 2025),
    ('U26', 'U28', 2023),
    ('U27', 'U29', 2025),
    ('U27', 'U30', 2026),
    ('U27', 'U31', 2025),
    ('U29', 'U30', 2025),
    ('U29', 'U39', 2026),
    ('U3', 'U19', 2023),
    ('U3', 'U21', 2025),
    ('U3', 'U23', 2026),
    ('U3', 'U4', 2026),
    ('U3', 'U7', 2023),
    ('U30', 'U31', 2023),
    ('U32', 'U33', 2025),
    ('U32', 'U34', 2023),
    ('U32', 'U35', 2023),
    ('U32', 'U37', 2025),
    ('U32', 'U38', 2026),
    ('U33', 'U35', 2025),
    ('U33', 'U37', 2026),
    ('U33', 'U38', 2025),
    ('U33', 'U39', 2025),
    ('U33', 'U40', 2023),
    ('U34', 'U36', 2024),
    ('U34', 'U39', 2024),
    ('U35', 'U36', 2023),
    ('U35', 'U38', 2023),
    ('U35', 'U40', 2024),
    ('U36', 'U37', 2024),
    ('U36', 'U38', 2023),
    ('U37', 'U38', 2025),
    ('U37', 'U39', 2026),
    ('U37', 'U40', 2023),
    ('U39', 'U40', 2023),
    ('U4', 'U22', 2025),
    ('U4', 'U28', 2024),
    ('U4', 'U6', 2023),
    ('U5', 'U11', 2026),
    ('U5', 'U13', 2024),
    ('U5', 'U15', 2023),
    ('U5', 'U16', 2023),
    ('U5', 'U30', 2023),
    ('U5', 'U9', 2023),
    ('U6', 'U25', 2026),
    ('U6', 'U27', 2023),
    ('U6', 'U31', 2024),
    ('U7', 'U17', 2026),
    ('U7', 'U19', 2023),
    ('U7', 'U22', 2025),
    ('U7', 'U23', 2026),
    ('U7', 'U24', 2025),
    ('U7', 'U26', 2026),
    ('U8', 'U10', 2024),
    ('U8', 'U12', 2023),
    ('U8', 'U13', 2026),
    ('U8', 'U15', 2025),
    ('U8', 'U25', 2024),
    ('U8', 'U33', 2025),
    ('U9', 'U14', 2024),
    ('U9', 'U15', 2026),
    ('U9', 'U16', 2023),
    ('U9', 'U31', 2023)
ON DUPLICATE KEY UPDATE usuario_a = usuario_a;

INSERT INTO postulacion (usuario_id, oferta_id, fecha, estado, decidido) VALUES
    ('U35', 'O1', '2026-11-06', 'aceptada', '2026-11-06'),
    ('U37', 'O1', '2026-11-03', 'en revision', NULL),
    ('U38', 'O2', '2026-11-03', 'enviada', NULL),
    ('U39', 'O2', '2026-11-07', 'en revision', NULL),
    ('U1', 'O3', '2026-11-04', 'aceptada', '2026-11-04'),
    ('U20', 'O3', '2026-11-07', 'aceptada', '2026-11-07'),
    ('U20', 'O5', '2026-11-06', 'enviada', NULL),
    ('U38', 'O5', '2026-11-05', 'enviada', NULL),
    ('U6', 'O6', '2026-11-06', 'en revision', NULL),
    ('U11', 'O8', '2026-11-06', 'aceptada', '2026-11-06'),
    ('U34', 'O8', '2026-11-04', 'en revision', NULL),
    ('U6', 'O11', '2026-11-04', 'aceptada', '2026-11-04'),
    ('U20', 'O11', '2026-11-06', 'en revision', NULL),
    ('U27', 'O11', '2026-11-01', 'enviada', NULL),
    ('U37', 'O12', '2026-11-07', 'en revision', NULL),
    ('U20', 'O14', '2026-11-05', 'enviada', NULL),
    ('U24', 'O14', '2026-11-01', 'enviada', NULL),
    ('U40', 'O15', '2026-11-04', 'enviada', NULL)
ON DUPLICATE KEY UPDATE usuario_id = usuario_id;

SET @auditoria_off = 0;
SET @notificaciones_off = 0;

COMMIT;

