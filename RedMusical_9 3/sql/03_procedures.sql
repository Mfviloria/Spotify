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
