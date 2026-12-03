"""Red Musical - API REST (Flask) sobre MySQL.

La interfaz (HTML/CSS/JS) es la misma de siempre; lo que cambió es el motor:
los datos viven en MySQL y la lógica de negocio está en la propia base
(funciones, procedimientos almacenados, vistas y triggers: ver /sql).
Esta aplicación solo expone la API y llama a esa lógica.
"""
import datetime
import decimal
import os
import threading
import time
import uuid

import networkx as nx
import pymysql
from flask import Flask, jsonify, render_template, request

import validacion as v
from db import DB, POOL, arr, ejecutar

app = Flask(__name__)
# Clave para firmar la cookie de sesion. Si no defines SECRET_KEY, se genera una por arranque
# (las sesiones se cierran al reiniciar el servidor).
app.secret_key = os.getenv("SECRET_KEY") or os.urandom(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  MAX_CONTENT_LENGTH=4 * 1024 * 1024)      # tope de subida (las fotos pesan <= 2 MB)
app.json.sort_keys = False          # conserva el orden de las columnas de cada consulta
app.json.ensure_ascii = False


def _json_extra(o):
    """Tipos que MySQL devuelve y Flask no sabe serializar como antes (fechas ISO, enteros)."""
    if isinstance(o, datetime.datetime):            # TIMESTAMP: la sesión de MySQL trabaja en UTC
        return o.isoformat() + "Z"
    if isinstance(o, datetime.date):
        return o.isoformat()
    if isinstance(o, decimal.Decimal):
        return int(o) if o == o.to_integral_value() else float(o)
    raise TypeError(f"{type(o).__name__} no es serializable")


app.json.default = _json_extra

# ---------------------------------------------------------------------
# Conexion a MySQL (pool de conexiones en db.py). Dentro de Docker el host es el
# nombre del servicio de la base de datos: "db".
# ---------------------------------------------------------------------
_CANDADO = threading.Lock()


def abrir_pool(intentos=30):
    """Abre el pool esperando a que la base de datos acepte conexiones (arranque de Docker)."""
    for i in range(intentos):
        try:
            POOL.open()
            return
        except Exception as e:                      # noqa: BLE001
            print(f"  Esperando a MySQL ({i + 1}/{intentos}): {e}", flush=True)
            time.sleep(2)
    raise SystemExit("No se pudo conectar a MySQL.")


class Aviso(Exception):
    """Mensaje de validacion para mostrar al usuario (equivale a st.warning).

    `campos` = nombres de los datos mal ingresados (claves del JSON); el navegador
    marca en rojo la casilla correspondiente.
    """

    def __init__(self, mensaje, campos=()):
        super().__init__(mensaje)
        self.campos = list(campos)


def q(sql, **params):
    """Ejecuta una consulta o un CALL y devuelve las filas como lista de diccionarios.

    Cada llamada es una transaccion. Los SIGNAL de la base (reglas de negocio de
    procedimientos y triggers) llegan al usuario como un Aviso con su mensaje.
    """
    if POOL.closed:
        with _CANDADO:
            if POOL.closed:
                abrir_pool()
    try:
        return ejecutar(sql, params)
    except pymysql.err.MySQLError as e:
        if e.args and e.args[0] == 1644:            # SIGNAL SQLSTATE '45000' (regla de negocio)
            raise Aviso(e.args[1])
        raise


def new_id(prefix):
    return f"{prefix}{uuid.uuid4().hex[:6]}"


# tablas permitidas para armar los <select> (no se interpola nada que venga del usuario)
OPCIONES = {"usuario": ("id", "nombre"), "empresa": ("id", "nombre"),
            "oferta": ("id", "titulo"), "habilidad": ("nombre", "nombre"),
            "proyecto": ("id", "nombre")}


def options(tabla):
    key, name = OPCIONES[tabla]
    rows = q(f"SELECT {key} AS k, {name} AS v FROM {tabla} ORDER BY v")
    return [{"k": r["k"], "v": r["v"]} for r in rows]


def nombre_de(lista, k):
    return next((x["v"] for x in lista if x["k"] == k), k)


def path_text(nodes, rels):
    out = str(nodes[0])
    for r, n in zip(rels, nodes[1:]):
        out += f" -[{r}]- {n}"
    return out


def exito(escena, titulo, detalle):
    return jsonify(ok=True, modal={"escena": escena, "titulo": titulo, "detalle": detalle})


def body():
    return request.get_json(silent=True) or {}


@app.errorhandler(Aviso)
def _aviso(e):
    return jsonify(warn=str(e), campos=e.campos)


@app.errorhandler(413)
def _muy_grande(e):
    return jsonify(warn="El archivo es demasiado grande (máximo 2 MB).", campos=[])


@app.errorhandler(Exception)
def _error(e):
    from werkzeug.exceptions import HTTPException
    if isinstance(e, HTTPException):
        return e
    codigo = e.args[0] if isinstance(e, pymysql.err.MySQLError) and e.args else None
    if codigo == 1062:                              # clave o índice único duplicado
        return jsonify(error="Ese dato ya existe en la base de datos (por ejemplo, un correo repetido)."), 409
    if codigo in (1451, 1452):                      # violación de clave foránea
        return jsonify(error="Alguno de los elementos elegidos ya no existe. Actualiza la pantalla e inténtalo de nuevo."), 409
    return jsonify(error=f"Error en la consulta: {e}"), 500


import portal  # noqa: E402  (portales de usuario/empresa + control de acceso por rol)
portal.register(app, q, Aviso, new_id, body, exito)


@app.get("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------------
# Acceso
# ---------------------------------------------------------------------
@app.get("/api/status")
def status():
    try:
        q("SELECT 1")
        ok = True
    except Exception:                               # noqa: BLE001
        ok = False
    # La app ya llega conectada a la base por variables de entorno: el navegador entra directo.
    return jsonify(conectado=ok, uri=f"mysql://{DB['host']}:{DB['port']}/{DB['database']}",
                   user=DB["user"], hay_pwd=bool(DB["password"]))


@app.post("/api/connect")
def connect():
    """Compatibilidad con la pantalla de conexion: la conexion real se configura por entorno."""
    q("SELECT 1")
    return jsonify(ok=True)


# ---------------------------------------------------------------------
# Catalogo para los <select>
# ---------------------------------------------------------------------
@app.get("/api/catalogo")
def catalogo():
    return jsonify(
        usuarios=options("usuario"),
        empresas=options("empresa"),
        ofertas=options("oferta"),
        habilidades=options("habilidad"),
        proyectos=options("proyecto"),
    )


# ---------------------------------------------------------------------
# 1. USUARIOS
# ---------------------------------------------------------------------
@app.post("/api/usuarios/crear")
def usuario_crear():
    d = body()
    nombre = (d.get("nombre") or "").strip()
    otro = d.get("rol") == "Otro"
    v.validar(Aviso,
              ("nombre", v.persona(nombre)),
              ("ciudad", v.ciudad(d.get("ciudad"))),
              ("email", v.email(d.get("email"), obligatorio=False)),
              ("rol", None if d.get("rol") else "Elige un rol para el usuario."),
              ("otro_rol", v.texto(d.get("otro_rol"), "El rol") if otro else None))
    rol = d.get("otro_rol", "").strip() if otro else (d.get("rol") or "")
    q("""INSERT INTO usuario (id, nombre, rol, ciudad, email)
         VALUES (%(id)s, %(n)s, %(r)s, %(c)s, %(e)s)""",
      id=new_id("U"), n=nombre, r=rol, c=d.get("ciudad", ""), e=(d.get("email") or "").strip())
    return exito("crear", "¡Usuario creado con éxito!", f"{nombre} ya hace parte de la red.")


@app.get("/api/usuarios")
def usuarios_listar():
    return jsonify(rows=q("""SELECT id, nombre, rol, ciudad, email FROM usuario ORDER BY nombre"""))


@app.post("/api/usuarios/actualizar")
def usuario_actualizar():
    d = body()
    cambios = {k: x.strip() for k, x in {"rol": d.get("rol"), "ciudad": d.get("ciudad"),
                                         "email": d.get("email")}.items() if x and x.strip()}
    if not cambios:
        raise Aviso("No escribiste nada para actualizar: elige un rol o escribe ciudad / email.",
                    ["ciudad", "email"])
    v.validar(Aviso,
              ("ciudad", v.ciudad(cambios.get("ciudad"))),
              ("email", v.email(cambios.get("email"), obligatorio=False)))
    q("""UPDATE usuario SET rol    = COALESCE(%(rol)s, rol),
                            ciudad = COALESCE(%(ciudad)s, ciudad),
                            email  = COALESCE(%(email)s, email)
         WHERE id = %(id)s""",
      id=d.get("id"), rol=cambios.get("rol"), ciudad=cambios.get("ciudad"), email=cambios.get("email"))
    return exito("actualiza", "¡Usuario actualizado!", "Los cambios se guardaron correctamente.")


@app.post("/api/usuarios/eliminar")
def usuario_eliminar():
    # ON DELETE CASCADE borra sus conexiones, habilidades, postulaciones, solicitudes y mensajes
    q("DELETE FROM usuario WHERE id = %(id)s", id=body().get("id"))
    return exito("eliminar", "Usuario eliminado", "Se borró junto con todas sus relaciones.")


# ---------------------------------------------------------------------
# 2. VINCULOS
# ---------------------------------------------------------------------
@app.post("/api/vinculos/conectar")
def v_conectar():
    d = body()
    a, b = d.get("a"), d.get("b")
    v.validar(Aviso, ("a", v.elegido(a, "el Usuario A")), ("b", v.elegido(b, "el Usuario B")))
    if a == b:
        raise Aviso("No puedes conectar a un usuario consigo mismo: elige dos usuarios distintos.", ["a", "b"])
    # el trigger trg_conexion_canonica ordena la pareja; si ya estaban conectados no pasa nada
    q("""INSERT INTO conexion (usuario_a, usuario_b) VALUES (%(a)s, %(b)s)
         ON DUPLICATE KEY UPDATE usuario_a = usuario_a""", a=a, b=b)
    us = options("usuario")
    return exito("conectar", "¡Conexión exitosa!",
                 f"{nombre_de(us, a)} y {nombre_de(us, b)} ahora están conectados.")


@app.post("/api/vinculos/trabaja")
def v_trabaja():
    d = body()
    v.validar(Aviso, ("u", v.elegido(d.get("u"), "un usuario")), ("e", v.elegido(d.get("e"), "una empresa")),
              ("cargo", v.texto(d.get("cargo"), "El cargo", obligatorio=False)))
    q("""INSERT INTO trabaja_en (usuario_id, empresa_id, cargo) VALUES (%(u)s, %(e)s, %(c)s)
         AS nuevo ON DUPLICATE KEY UPDATE cargo = nuevo.cargo""",
      u=d.get("u"), e=d.get("e"), c=(d.get("cargo") or "").strip())
    return exito("trabaja", "¡Vínculo laboral registrado!",
                 f"{nombre_de(options('usuario'), d.get('u'))} ahora trabaja en "
                 f"{nombre_de(options('empresa'), d.get('e'))}.")


@app.post("/api/vinculos/habilidad-nueva")
def v_hab_nueva():
    n = (body().get("nombre") or "").strip()
    v.validar(Aviso, ("nombre", v.texto(n, "El nombre de la habilidad", maximo=40)))
    q("INSERT INTO habilidad (nombre) VALUES (%(n)s) ON DUPLICATE KEY UPDATE nombre = nombre", n=n)
    return exito("habilidad", "¡Habilidad creada!", f"'{n}' ya está disponible.")


@app.post("/api/vinculos/habilidad")
def v_hab():
    d = body()
    v.validar(Aviso, ("u", v.elegido(d.get("u"), "un usuario")), ("h", v.elegido(d.get("h"), "una habilidad")),
              ("nivel", v.nivel(d.get("nivel", 3))))
    nivel = int(d.get("nivel", 3))
    q("""INSERT INTO usuario_habilidad (usuario_id, habilidad, nivel) VALUES (%(u)s, %(h)s, %(n)s)
         AS nuevo ON DUPLICATE KEY UPDATE nivel = nuevo.nivel""",
      u=d.get("u"), h=d.get("h"), n=nivel)
    niveles = {1: "Aficionado", 2: "Amateur", 3: "Intermedio", 4: "Profesional", 5: "Maestro"}
    return exito("habilidad", "¡Habilidad agregada!",
                 f"{nombre_de(options('usuario'), d.get('u'))} ahora domina {d.get('h')} "
                 f"a nivel {niveles.get(nivel, nivel)}.")


@app.post("/api/vinculos/proyecto")
def v_proyecto():
    d = body()
    pn = (d.get("nombre") or "").strip()
    v.validar(Aviso, ("nombre", v.texto(pn, "El nombre del proyecto")),
              ("tipo", v.opcion(d.get("tipo", "single"), ("single", "EP", "album"), "El tipo")))
    q("INSERT INTO proyecto (id, nombre, tipo) VALUES (%(id)s, %(n)s, %(t)s)",
      id=new_id("P"), n=pn, t=d.get("tipo", "single"))
    return exito("proyecto", "¡Proyecto creado con éxito!", f"'{pn}' ya está en construcción.")


@app.post("/api/vinculos/proyecto-vincular")
def v_proyecto_vincular():
    d = body()
    v.validar(Aviso, ("u", v.elegido(d.get("u"), "un usuario")), ("p", v.elegido(d.get("p"), "un proyecto")))
    q("""INSERT INTO participacion (usuario_id, proyecto_id) VALUES (%(u)s, %(p)s)
         ON DUPLICATE KEY UPDATE usuario_id = usuario_id""", u=d.get("u"), p=d.get("p"))
    return exito("vincular", "¡Vinculación exitosa!",
                 f"{nombre_de(options('usuario'), d.get('u'))} ahora participa en "
                 f"{nombre_de(options('proyecto'), d.get('p'))}.")


# ---------------------------------------------------------------------
# 3. EMPRESAS Y OFERTAS (+ postulaciones)
# ---------------------------------------------------------------------
@app.post("/api/empresas/registrar")
def e_registrar():
    d = body()
    en = (d.get("nombre") or "").strip()
    v.validar(Aviso, ("nombre", v.texto(en, "El nombre de la empresa")),
              ("tipo", v.opcion(d.get("tipo", "label"), ("label", "estudio", "festival", "otro"), "El tipo")),
              ("ciudad", v.ciudad(d.get("ciudad"))))
    q("INSERT INTO empresa (id, nombre, tipo, ciudad) VALUES (%(id)s, %(n)s, %(t)s, %(c)s)",
      id=new_id("E"), n=en, t=d.get("tipo", "label"), c=d.get("ciudad", ""))
    return exito("empresa", "¡Empresa registrada!", f"{en} ya tiene escenario en la red.")


@app.post("/api/empresas/oferta")
def e_oferta():
    d = body()
    ot = (d.get("titulo") or "").strip()
    v.validar(Aviso, ("e", v.elegido(d.get("e"), "una empresa")),
              ("titulo", v.texto(ot, "El título de la oferta", minimo=3, maximo=100)),
              ("tipo", v.opcion(d.get("tipo", "concierto"), ("concierto", "sesion", "colaboracion"), "El tipo")))
    q("CALL sp_publicar_oferta(%(e)s, %(id)s, %(t)s, %(tp)s, NULL, NULL)",
      e=d.get("e"), id=new_id("O"), t=ot, tp=d.get("tipo", "concierto"))
    return exito("oferta", "¡Oferta publicada!", f"'{ot}' ya está visible para los artistas.")


@app.post("/api/empresas/requisito")
def e_requisito():
    d = body()
    v.validar(Aviso, ("o", v.elegido(d.get("o"), "una oferta")), ("h", v.elegido(d.get("h"), "una habilidad")))
    q("CALL sp_agregar_requisito(%(o)s, %(h)s)", o=d.get("o"), h=d.get("h"))
    return exito("requisito", "¡Requisito añadido!", f"{d.get('h')} ahora es requisito de la oferta.")


@app.get("/api/ofertas")
def ofertas_listar():
    return jsonify(rows=q("""SELECT empresa, oferta, tipo, habilidades
                             FROM v_ofertas_detalle ORDER BY empresa"""))


@app.post("/api/postular")
def postular():
    d = body()
    v.validar(Aviso, ("u", v.elegido(d.get("u"), "un usuario")), ("o", v.elegido(d.get("o"), "una oferta")))
    q("""INSERT INTO postulacion (usuario_id, oferta_id) VALUES (%(u)s, %(o)s)
         ON DUPLICATE KEY UPDATE usuario_id = usuario_id""", u=d.get("u"), o=d.get("o"))
    return exito("postular", "¡Postulación enviada!",
                 f"{nombre_de(options('usuario'), d.get('u'))} se postuló a "
                 f"'{nombre_de(options('oferta'), d.get('o'))}'.")


@app.get("/api/postulaciones")
def postulaciones():
    return jsonify(rows=q("""SELECT usuario, oferta, empresa, CAST(fecha AS CHAR) AS fecha, estado
                             FROM v_postulaciones_detalle
                             ORDER BY v_postulaciones_detalle.fecha DESC, usuario"""))


# ---------------------------------------------------------------------
# 4. CAMINOS
# ---------------------------------------------------------------------
def _camino(origen, destino, maximo):
    """Camino mas corto usando el procedimiento sp_camino_mas_corto de la base de datos."""
    rows = q("CALL sp_camino_mas_corto(%(a)s, %(b)s, %(m)s, FALSE)", a=origen, b=destino, m=maximo)
    if not rows:
        return jsonify(found=False)
    r = rows[0]
    return jsonify(found=True, nodos=r["nodos"], tipos=r["tipos"], rels=r["rels"],
                   saltos=r["saltos"], texto=path_text(r["nodos"], r["rels"]))


@app.post("/api/camino")
def camino():
    d = body()
    tipo = d.get("tipo")
    if tipo not in ("usuario", "empresa", "oferta"):
        raise Aviso("Tipo de destino no válido.")
    return _camino(f"usuario:{d.get('a')}", f"{tipo}:{d.get('b')}", 8)


@app.post("/api/contactos")
def contactos():
    d = body()
    res = q("CALL sp_contactos_comunes(%(a)s, %(b)s)", a=d.get("a"), b=d.get("b"))
    return jsonify(rows=[{"contacto": r["nombre"], "rol": r["rol"]} for r in res])


# ---------------------------------------------------------------------
# 5. RECOMENDACIONES
# ---------------------------------------------------------------------
@app.get("/api/recomendaciones")
def recomendaciones():
    uid = request.args.get("id")
    contactos_ = q(f"""SELECT rec.nombre AS recomendado, rec.rol AS rol,
                             COUNT(DISTINCT c1.contacto) AS contactos_en_comun,
                             {arr('cu.nombre', distinct=True)} AS a_traves_de
                      FROM v_conexion_bi c1
                      JOIN v_conexion_bi c2 ON c2.usuario = c1.contacto AND c2.contacto <> c1.usuario
                      JOIN usuario rec ON rec.id = c2.contacto
                      JOIN usuario cu  ON cu.id  = c1.contacto
                      WHERE c1.usuario = %(id)s
                        AND NOT EXISTS (SELECT 1 FROM v_conexion_bi x
                                        WHERE x.usuario = c1.usuario AND x.contacto = c2.contacto)
                      GROUP BY rec.id
                      ORDER BY contactos_en_comun DESC, recomendado""", id=uid)
    empleos = q(f"""SELECT o.oferta AS oferta, o.empresa AS empresa,
                          (SELECT {arr('r.habilidad')}
                             FROM oferta_requisito r
                             JOIN usuario_habilidad uh ON uh.habilidad = r.habilidad AND uh.usuario_id = %(id)s
                            WHERE r.oferta_id = o.oferta_id) AS habilidades_que_cumples,
                          JSON_LENGTH(o.habilidades) AS requeridas,
                          fn_compatibilidad(%(id)s, o.oferta_id) AS compatibilidad_pct,
                          (SELECT COUNT(DISTINCT t.usuario_id)
                             FROM v_conexion_bi cb
                             JOIN trabaja_en t ON t.usuario_id = cb.contacto
                            WHERE cb.usuario = %(id)s AND t.empresa_id = o.empresa_id) AS contactos_en_empresa
                   FROM v_ofertas_detalle o
                   WHERE fn_compatibilidad(%(id)s, o.oferta_id) > 0
                     AND NOT EXISTS (SELECT 1 FROM postulacion p
                                     WHERE p.usuario_id = %(id)s AND p.oferta_id = o.oferta_id)
                   ORDER BY compatibilidad_pct DESC, contactos_en_empresa DESC, oferta""", id=uid)
    colab = q(f"""SELECT rec.nombre AS colaborador, rec.rol AS rol,
                        {arr('h.habilidad')} AS complementarias,
                        fn_distancia(CONCAT('usuario:', %(id)s), CONCAT('usuario:', rec.id), 4, TRUE) AS distancia
                 FROM usuario rec
                 JOIN usuario_habilidad h ON h.usuario_id = rec.id
                 WHERE rec.id <> %(id)s
                   AND NOT EXISTS (SELECT 1 FROM usuario_habilidad x
                                   WHERE x.usuario_id = %(id)s AND x.habilidad = h.habilidad)
                 GROUP BY rec.id
                 ORDER BY COUNT(*) DESC, distancia IS NULL, distancia, colaborador""", id=uid)
    return jsonify(contactos=contactos_, empleos=empleos, colaboradores=colab)


# ---------------------------------------------------------------------
# 6. ANALITICA
# ---------------------------------------------------------------------
@app.get("/api/analitica")
def analitica():
    edges = q("""SELECT ua.nombre AS a, ub.nombre AS b
                 FROM conexion c JOIN usuario ua ON ua.id = c.usuario_a JOIN usuario ub ON ub.id = c.usuario_b""")
    G = nx.Graph()
    G.add_nodes_from(r["nombre"] for r in q("SELECT nombre FROM usuario"))
    G.add_edges_from((e["a"], e["b"]) for e in edges)

    grado = q("""SELECT usuario, conexiones FROM v_grado_usuarios ORDER BY conexiones DESC, usuario""")
    pr = nx.pagerank(G) if G.number_of_edges() else {}
    for row in grado:
        row["pagerank"] = round(pr.get(row["usuario"], 0), 4)
    dem = q("SELECT habilidad, ofertas FROM v_demanda_habilidades ORDER BY ofertas DESC, habilidad")

    comunidades = []
    if G.number_of_edges():
        comms = nx.community.louvain_communities(G, seed=42)
        comunidades = [{"comunidad": i + 1, "tamaño": len(c), "miembros": ", ".join(sorted(c))}
                       for i, c in enumerate(sorted(comms, key=len, reverse=True))]

    k = q("""SELECT (SELECT COUNT(*) FROM usuario)   AS usuarios,
                    (SELECT COUNT(*) FROM empresa)   AS empresas,
                    (SELECT COUNT(*) FROM oferta)    AS ofertas,
                    (SELECT COUNT(*) FROM conexion)  AS conexiones""")[0]
    return jsonify(grado=grado, demanda=dem, comunidades=comunidades, kpis=k)


# ---------------------------------------------------------------------
# 7. ANALISIS GLOBAL (las 6 preguntas)
# ---------------------------------------------------------------------
@app.get("/api/global/<int:n>")
def global_q(n):
    a = request.args
    if n == 1:
        rows = q(f"""SELECT b.nombre AS usuario, {arr('ua.habilidad')} AS en_comun,
                           COUNT(*) AS total
                    FROM usuario_habilidad ua
                    JOIN usuario_habilidad ub ON ub.habilidad = ua.habilidad AND ub.usuario_id <> ua.usuario_id
                    JOIN usuario b ON b.id = ub.usuario_id
                    WHERE ua.usuario_id = %(id)s
                    GROUP BY b.id ORDER BY total DESC, usuario""", id=a.get("u"))
        return jsonify(rows=rows)
    if n == 2:
        rows = [{"contacto": r["nombre"]} for r in q("CALL sp_contactos_comunes(%(a)s, %(b)s)",
                                                       a=a.get("a"), b=a.get("b"))]
        return jsonify(rows=rows, vacio="No tienen contactos en común.")
    if n == 3:
        return _camino(f"usuario:{a.get('u')}", f"empresa:{a.get('e')}", 8)
    if n == 4:
        rows = q("""SELECT u.nombre AS candidato,
                           COUNT(DISTINCT r.habilidad) AS habilidades_cumplidas,
                           (SELECT COUNT(DISTINCT t.usuario_id)
                              FROM v_conexion_bi cb
                              JOIN trabaja_en t ON t.usuario_id = cb.contacto
                             WHERE cb.usuario = u.id AND t.empresa_id = o.empresa_id) AS contactos_en_empresa
                    FROM oferta o
                    JOIN oferta_requisito r    ON r.oferta_id = o.id
                    JOIN usuario_habilidad uh  ON uh.habilidad = r.habilidad
                    JOIN usuario u             ON u.id = uh.usuario_id
                    WHERE o.id = %(id)s
                    GROUP BY u.id, o.empresa_id
                    ORDER BY habilidades_cumplidas DESC, contactos_en_empresa DESC, candidato""", id=a.get("o"))
        return jsonify(rows=rows)
    if n == 5:
        miembros = q(f"""SELECT p1.nombre AS proyecto_1, p2.nombre AS proyecto_2,
                               {arr('u.nombre')} AS miembros_compartidos
                        FROM participacion a
                        JOIN participacion b ON b.usuario_id = a.usuario_id AND a.proyecto_id < b.proyecto_id
                        JOIN proyecto p1 ON p1.id = a.proyecto_id
                        JOIN proyecto p2 ON p2.id = b.proyecto_id
                        JOIN usuario u   ON u.id  = a.usuario_id
                        GROUP BY p1.id, p2.id ORDER BY proyecto_1, proyecto_2""")
        techs = q(f"""SELECT p1.nombre AS proyecto_1, p2.nombre AS proyecto_2,
                            {arr('h1.habilidad', distinct=True)} AS habilidades_compartidas
                     FROM participacion a
                     JOIN usuario_habilidad h1 ON h1.usuario_id = a.usuario_id
                     JOIN usuario_habilidad h2 ON h2.habilidad = h1.habilidad AND h2.usuario_id <> h1.usuario_id
                     JOIN participacion b ON b.usuario_id = h2.usuario_id AND a.proyecto_id < b.proyecto_id
                     JOIN proyecto p1 ON p1.id = a.proyecto_id
                     JOIN proyecto p2 ON p2.id = b.proyecto_id
                     GROUP BY p1.id, p2.id ORDER BY proyecto_1, proyecto_2""")
        return jsonify(miembros=miembros, tecnologias=techs)
    if n == 6:
        rows = q("SELECT habilidad, ofertas FROM v_demanda_habilidades ORDER BY ofertas DESC, habilidad")
        return jsonify(rows=rows)
    return jsonify(error="Pregunta no válida"), 404


# ---------------------------------------------------------------------
# 8. GRAFO (visualizacion de toda la red)
# ---------------------------------------------------------------------
@app.get("/api/grafo")
def grafo():
    nodos = q("SELECT clave AS id, tipo, nombre, rol, ciudad, subtipo FROM v_nodos")
    aristas = q("SELECT origen AS source, destino AS target, rel FROM v_grafo_aristas_dirigidas")
    return jsonify(nodos=nodos, aristas=aristas)


if __name__ == "__main__":
    # Modo desarrollo (python app.py). En Docker se usa gunicorn (ver app/Dockerfile).
    port = int(os.getenv("PORT", "5001"))
    abrir_pool()
    print(f"\n  Red Musical -> http://localhost:{port}\n")
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=port, debug=False)
