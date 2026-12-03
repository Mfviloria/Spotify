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
