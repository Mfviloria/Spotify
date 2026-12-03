# Red Musical

Red social y bolsa de trabajo para músicos: los artistas arman su perfil y habilidades, se conectan entre sí, chatean y se postulan a ofertas; las empresas (sellos, estudios, festivales) publican ofertas y eligen candidatos.

**Proyecto Final – Bases de Datos.** API REST (Flask) + MySQL 8 con lógica programable (funciones, procedimientos, vistas y triggers), desplegados con Docker (contenedor `app` + contenedor `db`).

![Arquitectura](docs/arquitectura.png)

## Ejecutar (con tu MySQL local, el de Workbench)

```bash
sh cargar_base_local.sh      # solo la primera vez (Windows: CARGAR_BASE.bat); llena la base del .env
docker compose up -d --build
```
Abre <http://localhost:5001>. La app usa la base y el usuario definidos en `.env` (por defecto `Spotify`), a traves de `host.docker.internal`. Todo lo que hagas en la pagina se ve en Workbench al refrescar el esquema.
Si prefieres Workbench para cargar: abre `sql/cargar_todo.sql` y ejecutalo completo (necesita `SET GLOBAL log_bin_trust_function_creators = 1;` con root).
Para usar una base dentro de Docker en vez de la local: `docker compose -f docker-compose.docker-db.yml up -d --build` (con el `.env.example` original de ese modo).
Entra como **Artista**, **Empresa** o **Admin** (clave `ADMIN_PASSWORD`, por defecto `admin1234`).
Los usuarios de prueba no tienen contraseña: la primera que escribas al ingresar (con su correo, p. ej. `andrea.molina@mail.com`) queda guardada.

| Comando | Para qué |
|---|---|
| `docker compose logs -f app` | ver la API |
| `docker compose exec db sh -c 'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"'` | consola SQL (el puerto 3306 no se publica) |
| `docker compose run --rm seed` | recargar datos de prueba (idempotente) |
| `docker compose down` | detener (los datos se conservan en el volumen `mysqldata`) |
| `docker compose down -v` | detener **y borrar** la base de datos |

Los scripts de `sql/` se ejecutan **una sola vez**, al crear el volumen. Si los modificas: `docker compose down -v && docker compose up -d --build`.

## Base compartida para todo el grupo

Para que todos vean los mismos datos, el grupo usa **un solo MySQL en la nube** y cada quien corre solo la app:

1. **Una persona** crea un MySQL 8 (p. ej. Aiven «Developer», unos 5 USD/mes que se pueden repartir; el plan gratis de MySQL de Aiven ya no admite servicios nuevos) y una base `redmusical`. Pasa al grupo host, puerto, usuario y clave.
2. **Todos:** `cp .env.remoto.example .env`, pegan esos datos y **conservan la misma `SECRET_KEY`** si quieren compartir sesiones.
3. **Esa misma persona, una sola vez:** `sh cargar_base_remota.sh` (crea tablas, triggers y datos de prueba usando Docker; no hace falta instalar MySQL).
4. **Cada integrante:** `docker compose -f docker-compose.remoto.yml up -d --build` y abre <http://localhost:5001>.

Si al cargar sale el error 1419 («You do not have the SUPER privilege and binary logging is enabled»), activa `log_bin_trust_function_creators = ON` en los ajustes del servicio y repite. Si cambia la estructura, solo una persona la actualiza en la base compartida y el resto hace `git pull`. Para cifrar verificando el certificado, descarga el `ca.pem` del servicio y define `MYSQL_SSL_CA`.

## Novedades

- **Saltos del grafo (admin):** campo numérico «Saltos» (0 = toda la red, hasta 20). Si no hay nodo elegido, parte del más conectado; haz clic en otro nodo para cambiar el origen.
- **Ver perfiles:** al hacer clic en el nombre o la foto de una persona o empresa (Personas, Empresas, Candidatos, Solicitudes, Notificaciones, Mensajes, Ofertas) se abre su perfil. Los artistas ven a otros artistas y a las empresas; las empresas ven a los artistas. El correo de un artista es privado: solo lo ven sus conexiones, una empresa con la que ya hay una postulación o invitación, y el administrador.
- **Grafo:** cuando una empresa acepta a un artista aparece una arista directa amarilla (`ACEPTADO_POR`) entre ambos. Para una base ya creada basta con recargar las vistas: `docker compose exec -T db sh -c 'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' < sql/04_views.sql` (no borra datos).
- **Tildes y símbolos raros:** los scripts de `sql/` ahora fuerzan UTF-8. Si tu base ya se creó con la versión anterior y ves «Ã¡» o «Â«» en los avisos, corre una vez `sh reparar_codificacion.sh` (recrea funciones, procedimientos y triggers y corrige los avisos ya guardados; no borra datos).
- **Notificaciones:** pestaña «Notificaciones» para artistas (invitaciones de empresas y respuestas a sus postulaciones) y para empresas (artistas interesados en sus ofertas), con insignia de no leídas y aviso en vivo.
- **Invitar a postularse:** en «Candidatos», la empresa puede invitar a un artista a una oferta.
- **Fotos y logos:** el artista sube su foto (Mi perfil) y la empresa su logo (Mi empresa). PNG/JPG/GIF/WEBP, máx. 2 MB; se guardan en la base (MEDIUMBLOB) y se muestran en toda la interfaz.

> Las tablas nuevas requieren recrear la base: `docker compose down -v && docker compose up -d --build`.

> **Si vienes de la versión con PostgreSQL:** actualiza tu `.env` (las variables ahora son `MYSQL_*`, ver `.env.example`) y ejecuta `docker compose down -v` una vez para borrar el volumen antiguo `pgdata`.

## Estructura

```
├── docker-compose.yml      # app (Flask) + db (MySQL 8) + red + volumen (+ servicio seed)
├── .env.example
├── app/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── src/                # API Flask (app.py, portal.py, db.py, validacion.py) + interfaz (static/, templates/)
├── sql/
│   ├── 01_schema.sql       # 16 tablas + bitácora, 3FN (incluye foto_usuario, logo_empresa, notificacion)
│   ├── 02_functions.sql    # 2 funciones + 2 procedimientos de consulta (contactos comunes, camino más corto)
│   ├── 03_procedures.sql   # 7 procedimientos (incluye sp_invitar_candidato)
│   ├── 04_views.sql        # 8 vistas
│   ├── 05_triggers.sql     # 17 triggers (8 de negocio + 9 de auditoría) + sp_registrar_auditoria
│   ├── 06_seed.sql         # datos de prueba (generado por poblar_datos.py)
│   └── poblar_datos.py
├── docs/                   # diagrama_er.png, arquitectura.png, documento
└── legacy/                 # versión Streamlit/Neo4j anterior (ya no se usa)
```

## Modelo de datos

![Modelo ER](docs/diagrama_er.png)

17 tablas (16 de negocio + `auditoria`), normalizadas a 3FN: las relaciones N:M (`usuario_habilidad`, `oferta_requisito`, `participacion`, `trabaja_en`, `conexion`, `postulacion`) son tablas propias con clave compuesta; ningún atributo no clave depende de otro no clave. Diccionario de datos completo en [`docs/documento.docx`](docs/documento.docx).

## Lógica en la base de datos

| Tipo | Nombre | Propósito |
|---|---|---|
| Función | `fn_compatibilidad(usuario, oferta)` | % de requisitos de la oferta que cumple el artista |
| Procedimiento | `sp_contactos_comunes(a, b)` | amigos en común (devuelve una tabla: en MySQL una función solo devuelve un valor) |
| Procedimiento | `sp_camino_mas_corto(origen, destino, max, solo_conexiones)` | BFS sobre la red completa (usuarios, empresas, ofertas, habilidades, proyectos); devuelve nodos/tipos/relaciones como arreglos JSON |
| Función | `fn_distancia(origen, destino, max, solo_conexiones)` | saltos de ese camino (BFS con CTE recursiva) |
| Procedimiento | `sp_solicitar_conexion` | envía solicitud o conecta si ya había una cruzada (transacción) |
| Procedimiento | `sp_responder_solicitud` | acepta/rechaza y crea la conexión (transacción) |
| Procedimiento | `sp_guardar_habilidades` | alta en catálogo + nivel de varias habilidades (todo o nada) |
| Procedimiento | `sp_publicar_oferta` | crea oferta + requisitos (todo o nada) |
| Procedimiento | `sp_agregar_requisito` | añade requisito creando la habilidad si falta |
| Procedimiento | `sp_decidir_postulacion` | la empresa acepta/rechaza (valida que la oferta sea suya) |
| Procedimiento | `sp_invitar_candidato` | la empresa invita a un artista a postularse (valida oferta propia, sin duplicados) y le genera una notificación |
| Vista | `v_ofertas_detalle` | oferta + empresa + requisitos (3 tablas) |
| Vista | `v_postulaciones_detalle` | postulación + usuario + oferta + empresa (4 tablas) |
| Vista | `v_conexion_bi`, `v_grado_usuarios`, `v_demanda_habilidades` | conexiones simétricas, analítica |
| Vista | `v_nodos`, `v_grafo_aristas_dirigidas`, `v_grafo_aristas` | la red como grafo (caminos y visualización) |
| Trigger | `trg_conexion_canonica` / `_upd` | una fila por pareja (a < b) y sin auto-conexión |
| Trigger | `trg_solicitud_validar` | nadie se envía una solicitud a sí mismo |
| Trigger | `trg_conexion_limpiar_solicitudes` | al conectarse, borra solicitudes pendientes |
| Trigger | `trg_postulacion_decision` | al cambiar el estado fija `decidido` y reinicia `avisada` |
| Trigger | `trg_mensaje_validar` | el chat solo entre conectados, 1–500 caracteres |
| Trigger | `trg_postulacion_notificar_ins/_upd` | artista interesado → notificación a la empresa; empresa acepta/rechaza → notificación al artista |
| Trigger | `trg_aud_<usuario\|oferta\|postulacion>_ins/_upd/_del` | auditoría en la tabla `auditoria` vía `sp_registrar_auditoria` (sin hashes de contraseña) |

## API REST

La interfaz web y cualquier cliente usan la misma API (JSON, sesión por cookie). Algunas rutas:

| Recurso | Rutas |
|---|---|
| Sesión | `POST /api/login`, `/api/registro`, `/api/logout`, `GET /api/session` |
| Usuarios (CRUD, admin) | `POST /api/usuarios/crear`, `GET /api/usuarios`, `POST /api/usuarios/actualizar`, `/api/usuarios/eliminar` |
| Empresas / ofertas | `POST /api/empresas/registrar`, `/api/empresas/oferta`, `/api/empresas/requisito`, `GET /api/ofertas` |
| Postulaciones | `POST /api/postular`, `GET /api/postulaciones` |
| Red y análisis | `POST /api/camino`, `/api/contactos`, `GET /api/recomendaciones`, `/api/analitica`, `/api/global/<1-6>`, `/api/grafo` |
| Portal artista | `/api/u/*` (perfil, habilidades, ofertas, personas, solicitudes, chat, empresas) |
| Portal empresa | `/api/e/*` (ofertas, requisitos, candidatos, solicitudes, decidir) |

## Notas de diseño
- El navegador solo habla con `app`; la base **no publica puertos** (la app usa el host `db` dentro de la red Docker).
- La app no guarda estado en memoria: sesión en cookie firmada (`SECRET_KEY`) y datos en MySQL. Con `WEB_CONCURRENCY>1` define `SECRET_KEY`.
- Cambio respecto a la versión anterior: Neo4j fue reemplazado por una base relacional (los caminos y recomendaciones del grafo se calculan con SQL); las rutas y la interfaz no cambiaron.
- **Diferencias propias de MySQL** (frente a la versión PostgreSQL):
  - Los «arreglos» (habilidades de una oferta, caminos…) son **JSON**; la API los convierte a listas.
  - No hay índices parciales: el correo único usa un índice funcional que ignora los vacíos. La colación `utf8mb4_0900_ai_ci` compara sin distinguir mayúsculas ni tildes.
  - MySQL no permite `CHECK` en columnas con clave foránea en cascada: «a < b» (`conexion`) y «de ≠ para» (`solicitud_conexion`) viven en triggers.
  - Las acciones en cascada (`ON DELETE CASCADE`) **no activan triggers**: al borrar un usuario solo se audita la fila de `usuario`.
  - Los procedimientos que devuelven datos (`sp_solicitar_conexion`, `sp_responder_solicitud`, `sp_decidir_postulacion`) terminan con un `SELECT` en vez de parámetros `INOUT`.
  - La API trabaja con autocommit desactivado: cada consulta o `CALL` es una transacción y se deshace entera si algo falla.
