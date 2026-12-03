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
