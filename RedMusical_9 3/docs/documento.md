---
title: "Red Musical — Proyecto Final de Bases de Datos"
---

# 1. Problema y alcance

Los músicos independientes encuentran trabajo por contactos informales y las empresas del sector (sellos, estudios, festivales) no tienen forma ágil de hallar talento con las habilidades exactas. **Red Musical** conecta ambos lados: los artistas registran habilidades con nivel, se conectan entre sí (solicitud + aceptación), chatean y se postulan a ofertas; las empresas publican ofertas con habilidades requeridas, ven candidatos ordenados por compatibilidad y aceptan o rechazan. Un administrador gestiona todo el catálogo y consulta analítica de la red (grado, PageRank, comunidades, demanda de habilidades, caminos más cortos).

# 2. Modelo de datos

Motor: **MySQL 8.0**. 14 tablas relacionales en 3FN: las relaciones N:M son tablas propias con clave compuesta y no hay dependencias transitivas (p. ej. el nombre de la empresa de una oferta no se repite en `oferta`: se obtiene con `empresa_id`).

![Diagrama ER (la tabla `auditoria`, sin relaciones, la llenan los triggers)](diagrama_er.png)

## Diccionario de datos

| Tabla | Columnas principales (PK subrayada con *) | Descripción |
|---|---|---|
| usuario | id*, nombre, rol, ciudad, email (único), pwd_hash | Artista o persona de la red |
| empresa | id*, nombre, tipo (label/estudio/festival/otro), ciudad, email, pwd_hash | Sello, estudio o festival |
| habilidad | nombre*, categoria | Catálogo de habilidades |
| proyecto | id*, nombre, tipo (single/EP/album), anio | Obra musical |
| oferta | id*, empresa_id→empresa, titulo, tipo (concierto/sesion/colaboracion), descripcion | Oferta publicada |
| usuario_habilidad | (usuario_id*, habilidad*), nivel 1–5 | Habilidades de cada artista |
| oferta_requisito | (oferta_id*, habilidad*) | Habilidades que pide una oferta |
| conexion | (usuario_a*, usuario_b*), desde | Conexión simétrica; una fila por pareja con a < b |
| trabaja_en | (usuario_id*, empresa_id*), cargo | Vínculo laboral |
| participacion | (usuario_id*, proyecto_id*) | Quién participa en qué proyecto |
| postulacion | (usuario_id*, oferta_id*), fecha, estado, decidido, avisada | Postulación y decisión de la empresa |
| solicitud_conexion | id*, de→usuario, para→usuario, fecha | Solicitudes pendientes |
| mensaje | id*, de→usuario, para→usuario, texto (≤500), ts, leido | Chat entre conectados |
| auditoria | id*, tabla, operacion, antes, despues (JSON), usuario_bd, fecha | Bitácora de cambios |

Integridad: claves foráneas con `ON DELETE CASCADE` (borrar un usuario u oferta limpia lo dependiente), `CHECK` en estados, tipos y niveles, e índice único funcional sobre el correo (ignora los vacíos). Las reglas «a < b» de `conexion` y «de ≠ para» de `solicitud_conexion` las aplican triggers, porque MySQL no permite `CHECK` sobre columnas con clave foránea en cascada.

# 3. Arquitectura y contenedores

![Arquitectura: cliente → contenedor app → contenedor db](arquitectura.png)

`docker-compose.yml` orquesta dos contenedores en la red `red`: **app** (Flask + gunicorn, expone la API REST y la interfaz web en el puerto 5001) y **db** (MySQL 8, sin puertos publicados). La app llega a la base con el host `db`. El volumen `mysqldata` conserva los datos; los scripts `sql/01…06` se montan en `docker-entrypoint-initdb.d` y construyen esquema, lógica y datos de prueba al crear el volumen. Un servicio opcional `seed` recarga los datos. Configuración por variables de entorno (`.env`).

**API REST.** CRUD de usuarios, empresas, ofertas, habilidades y postulaciones; portal de artista (`/api/u/*`) y de empresa (`/api/e/*`) con control de acceso por rol; consultas de red (`/api/camino`, `/api/recomendaciones`, `/api/analitica`, `/api/global/1–6`, `/api/grafo`). Cada endpoint delega en la lógica de la base.

# 4. Funciones, procedimientos, vistas y triggers (justificación)

**Funciones**

- `fn_compatibilidad(usuario, oferta)`: calcula el % de requisitos que cumple el artista. Centraliza una regla de negocio usada para recomendar empleos y ordenar candidatos.
- `fn_distancia(origen, destino, max, solo_conexiones)`: número de saltos (o NULL), usado para ordenar empresas y colaboradores por cercanía. Es un BFS por niveles con una CTE recursiva que guarda cada nodo con el nivel en que se alcanza (`UNION`, no `UNION ALL`), así que no hay explosión combinatoria de caminos.

En MySQL una función solo puede devolver un valor, por eso las dos consultas que devuelven tablas son procedimientos:

- `sp_contactos_comunes(a, b)`: devuelve los amigos en común; base de «amigos de amigos» y de la pregunta de contactos compartidos.
- `sp_camino_mas_corto(origen, destino, max, solo_conexiones)`: BFS sobre la vista `v_grafo_aristas` con una tabla temporal de niveles; reconstruye el camino hacia atrás y devuelve nodos, tipos y relaciones como arreglos JSON. Responde cómo llegar de un artista a otra persona, empresa u oferta.

**Procedimientos almacenados** (cada `CALL` corre dentro de la transacción de la conexión, que la API deshace entera si algo falla: no queda nada a medias)

- `sp_solicitar_conexion`: valida que no estén conectados ni haya solicitud previa; si la otra persona ya había enviado una, conecta de inmediato.
- `sp_responder_solicitud`: acepta (crea la conexión) o rechaza, borrando la solicitud.
- `sp_guardar_habilidades`: da de alta en el catálogo las habilidades nuevas y registra los niveles de varias a la vez.
- `sp_publicar_oferta`: crea la oferta y todos sus requisitos de forma atómica.
- `sp_agregar_requisito`: añade un requisito creando la habilidad si no existe.
- `sp_decidir_postulacion`: verifica que la oferta pertenezca a la empresa y registra la decisión.

**Vistas**

- `v_ofertas_detalle` (oferta + empresa + requisitos) y `v_postulaciones_detalle` (postulación + usuario + oferta + empresa): evitan repetir JOINs de varias tablas en la API.
- `v_conexion_bi`: expone la conexión simétrica en ambos sentidos; simplifica toda consulta de «mis contactos».
- `v_grado_usuarios` y `v_demanda_habilidades`: analítica (conexiones por persona, habilidades más pedidas).
- `v_nodos`, `v_grafo_aristas_dirigidas`, `v_grafo_aristas`: presentan la base relacional como grafo para los caminos y la visualización.

**Triggers**

- `trg_conexion_canonica` y `trg_conexion_canonica_upd` (BEFORE INSERT/UPDATE, *validación*): una conexión es simétrica; guarda una sola fila con a < b y prohíbe conectar a alguien consigo mismo.
- `trg_solicitud_validar` (BEFORE INSERT, *validación*): nadie puede enviarse una solicitud a sí mismo.
- `trg_conexion_limpiar_solicitudes` (AFTER INSERT, *actualización automática*): al conectarse dos personas elimina las solicitudes pendientes entre ellas.
- `trg_postulacion_decision` (BEFORE UPDATE, solo actúa si cambia `estado`, *actualización automática*): al cambiar el estado fija la fecha de decisión y reactiva el aviso al artista.
- `trg_mensaje_validar` (BEFORE INSERT, *validación*): el chat solo existe entre conectados y el texto debe tener 1–500 caracteres; la regla vive en la base aunque la API se omita.
- `trg_aud_<tabla>_ins/_upd/_del` para `usuario`, `oferta` y `postulacion` (AFTER, *auditoría*; nueve triggers porque MySQL no permite uno por varios eventos): llaman a `sp_registrar_auditoria`, que guarda en `auditoria` el antes y el después como JSON, excluyendo el hash de contraseña. Las eliminaciones en cascada no activan triggers en MySQL.

# 5. Datos de prueba, pruebas y conclusiones

`sql/06_seed.sql` (generado con semilla fija por `sql/poblar_datos.py`) carga 40 usuarios de 6 ciudades, 10 empresas, 20 habilidades, 12 proyectos, 16 ofertas, ~115 conexiones y postulaciones en distintos estados. Se probó el despliegue completo contra MySQL 8.0: carga de los seis scripts sin errores y recorrido de todos los endpoints (admin, artista y empresa) verificando respuestas, reglas de los triggers y atomicidad de los procedimientos.

**Lecciones aprendidas.** (1) Migrar un modelo de grafo a relacional exige decidir qué parte es dato (tablas) y cuál es consulta (vistas y funciones): las relaciones del grafo se volvieron tablas y vistas, y los caminos, una función. (2) Poner las reglas en la base (triggers y procedimientos) hace los datos correctos aunque cambie el cliente. (3) Una app sin estado en memoria permite escalar contenedores sin cambiar el código.


## Ampliación: notificaciones, fotos y saltos del grafo

- **Tablas nuevas:** `notificacion` (para = usuario|empresa, tipo = postulacion|invitacion|decision, FK a usuario, empresa y oferta, bandera `leida`), `foto_usuario` y `logo_empresa` (imagen en `MEDIUMBLOB`, 1:1 con su dueño, `ON DELETE CASCADE`).
- **Triggers:** `trg_postulacion_notificar_ins` avisa a la empresa cuando un artista se postula; `trg_postulacion_notificar_upd` avisa al artista cuando la empresa acepta o rechaza. El poblado inicial los desactiva con `@notificaciones_off`.
- **Procedimiento:** `sp_invitar_candidato(empresa, oferta, usuario)` valida que la oferta sea de la empresa, que el artista no esté ya postulado ni invitado, y registra la invitación.
- **Imágenes:** se validan por firma de archivo (no solo por extensión) y tamaño ≤ 2 MB; se sirven en `/api/foto/<usuario|empresa>/<id>` con ETag.
- **Grafo:** el administrador fija el número de saltos (0–20) desde el nodo elegido.

- **Perfiles consultables:** `GET /api/ver/usuario/<id>` y `GET /api/ver/empresa/<id>` (cualquier sesión iniciada). Devuelven habilidades, proyectos, trayectoria y, según quién mira, la relación de conexión, contactos en común, encaje con las ofertas de la empresa o con las del artista. El correo de un artista solo se incluye si hay conexión, postulación o invitación.
