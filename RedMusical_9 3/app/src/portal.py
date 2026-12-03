"""Portales de Usuario y Empresa + autenticacion por rol.

Roles:
  - admin    : ve y administra todo (la app original). Clave: ADMIN_PASSWORD.
  - usuario  : /api/u/*  (ofertas segun su perfil, personas, empresas, postulaciones)
  - empresa  : /api/e/*  (publica ofertas, ve candidatos, revisa solicitudes y decide)

Las contrasenas se guardan con hash (columna `pwd_hash`), nunca en claro.
La logica de negocio vive en la base de datos (funciones, procedimientos, vistas y triggers);
aqui solo se llaman: sp_solicitar_conexion, sp_responder_solicitud, sp_guardar_habilidades,
sp_publicar_oferta, sp_agregar_requisito, sp_decidir_postulacion, fn_distancia, vistas v_*.
"""
import hmac
import json
import os
import re

import validacion as v
from db import arr

from flask import Response, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin1234")
NIVELES = {1: "Aficionado", 2: "Amateur", 3: "Intermedio", 4: "Profesional", 5: "Maestro"}
ESTADOS = ("enviada", "aceptada", "rechazada")
TABLA_ROL = {"usuario": "usuario", "empresa": "empresa"}      # lista blanca para armar SQL


def register(app, q, Aviso, new_id, body, exito):
    """Registra las rutas del portal en la app de Flask."""

    # ------------------------------------------------------------------
    # Control de acceso: cada grupo de rutas exige su rol
    # ------------------------------------------------------------------
    PUBLICAS = {"/", "/api/status", "/api/connect", "/api/session", "/api/login",
                "/api/registro", "/api/logout"}

    @app.before_request
    def _guard():
        p = request.path
        if not p.startswith("/api/") or p in PUBLICAS:
            return None
        rol = session.get("rol")
        if p.startswith("/api/foto/"):          # fotos y logos: los ve cualquier sesión iniciada
            return None if rol else (jsonify(error="Inicia sesión.", auth=False), 401)
        if p.startswith("/api/ver/"):           # perfiles: los ve cualquier sesión iniciada
            return None if rol else (jsonify(error="Inicia sesión.", auth=False), 401)
        necesario = "usuario" if p.startswith("/api/u/") else "empresa" if p.startswith("/api/e/") else "admin"
        if rol != necesario:
            return jsonify(error="Tu sesión no tiene permiso para esto. Inicia sesión de nuevo.",
                           auth=False), 401
        return None

    def yo():
        return session.get("id")

    # ------------------------------------------------------------------
    # Sesion
    # ------------------------------------------------------------------
    @app.get("/api/session")
    def sesion():
        return jsonify(rol=session.get("rol"), id=session.get("id"), nombre=session.get("nombre"))

    @app.post("/api/logout")
    def logout():
        session.clear()
        return jsonify(ok=True)

    def _abrir(rol, id_, nombre):
        session.clear()
        session.update(rol=rol, id=id_, nombre=nombre)
        return jsonify(ok=True, rol=rol, id=id_, nombre=nombre)

    @app.post("/api/login")
    def login():
        d = body()
        rol = d.get("rol")
        ident = (d.get("ident") or "").strip()
        pwd = d.get("pwd") or ""
        if rol == "admin":
            if not pwd:
                raise Aviso("Escribe la clave de administrador.", ["pwd"])
            if not hmac.compare_digest(pwd.encode(), ADMIN_PASSWORD.encode()):
                raise Aviso("Clave de administrador incorrecta.", ["pwd"])
            return _abrir("admin", "admin", "Administrador")
        if rol not in TABLA_ROL:
            raise Aviso("Elige cómo quieres ingresar.")
        v.validar(Aviso,
                  ("ident", None if ident else "Escribe tu correo (o tu nombre)."),
                  ("pwd", None if pwd else "Escribe tu contraseña."))
        tabla = TABLA_ROL[rol]
        rows = q(f"""SELECT id, nombre, pwd_hash AS pwd,
                            (lower(email) = lower(%(i)s)) AS por_correo
                     FROM {tabla}
                     WHERE lower(email) = lower(%(i)s) OR lower(nombre) = lower(%(i)s)
                     ORDER BY por_correo DESC LIMIT 1""", i=ident)
        if not rows:
            raise Aviso(f"No encontramos ninguna cuenta con «{ident}». Revisa el correo o nombre, "
                        "o créala en «Crear cuenta».", ["ident"])
        n = rows[0]
        if not n["pwd"]:
            # Cuenta que ya existia en la base y nunca tuvo clave: la primera clave la define
            if len(pwd) < 6:
                raise Aviso("Primer ingreso de esta cuenta: elige una contraseña de al menos 6 caracteres "
                            f"(escribiste {len(pwd)}).", ["pwd"])
            q(f"UPDATE {tabla} SET pwd_hash = %(p)s WHERE id = %(id)s", id=n["id"], p=generate_password_hash(pwd))
        elif not check_password_hash(n["pwd"], pwd):
            raise Aviso("La contraseña es incorrecta para esta cuenta.", ["pwd"])
        return _abrir(rol, n["id"], n["nombre"])

    @app.post("/api/registro")
    def registro():
        d = body()
        rol = d.get("rol")
        nombre = (d.get("nombre") or "").strip()
        email = (d.get("email") or "").strip().lower()
        pwd = d.get("pwd") or ""
        if rol not in TABLA_ROL:
            raise Aviso("Elige si eres usuario o empresa.")
        v.validar(Aviso,
                  ("nombre", v.persona(nombre) if rol == "usuario"
                   else v.texto(nombre, "El nombre de la empresa")),
                  ("email", v.email(email)),
                  ("ciudad", v.ciudad(d.get("ciudad"))),
                  ("pwd", v.clave(pwd)))
        tabla = TABLA_ROL[rol]
        if q(f"SELECT id FROM {tabla} WHERE lower(email) = %(e)s LIMIT 1", e=email):
            raise Aviso(f"Ya existe una cuenta con el correo «{email}». Ingresa o usa otro correo.", ["email"])
        h = generate_password_hash(pwd)
        if rol == "usuario":
            nid = new_id("U")
            q("""INSERT INTO usuario (id, nombre, rol, ciudad, email, pwd_hash)
                 VALUES (%(id)s, %(n)s, %(r)s, %(c)s, %(e)s, %(p)s)""",
              id=nid, n=nombre, r=d.get("rol_musical", ""), c=d.get("ciudad", ""), e=email, p=h)
        else:
            nid = new_id("E")
            q("""INSERT INTO empresa (id, nombre, tipo, ciudad, email, pwd_hash)
                 VALUES (%(id)s, %(n)s, %(t)s, %(c)s, %(e)s, %(p)s)""",
              id=nid, n=nombre, t=d.get("tipo_empresa", "label"), c=d.get("ciudad", ""), e=email, p=h)
        return _abrir(rol, nid, nombre)

    # ------------------------------------------------------------------
    # Utilidades compartidas
    # ------------------------------------------------------------------
    def habilidades_de(uids):
        """{uid: [{'nombre','nivel'}]} para varios usuarios."""
        uids = list(uids)
        if not uids:
            return {}
        rows = q("""SELECT usuario_id AS id, habilidad AS h, nivel FROM usuario_habilidad
                    WHERE usuario_id IN %(ids)s ORDER BY nivel DESC, habilidad""", ids=uids)
        out = {}
        for r in rows:
            out.setdefault(r["id"], []).append({"nombre": r["h"], "nivel": r["nivel"]})
        return out

    def requisitos_de(oids):
        oids = list(oids)
        if not oids:
            return {}
        rows = q(f"""SELECT oferta_id AS id, {arr('habilidad')} AS reqs FROM oferta_requisito
                    WHERE oferta_id IN %(ids)s GROUP BY oferta_id""", ids=oids)
        return {r["id"]: sorted(r["reqs"]) for r in rows}

    def compat(reqs, tiene):
        """(% de requisitos cumplidos, cumplidos, faltantes)."""
        cumple = [h for h in reqs if h in tiene]
        falta = [h for h in reqs if h not in tiene]
        pct = round(100 * len(cumple) / len(reqs)) if reqs else 0
        return pct, cumple, falta

    # ------------------------------------------------------------------
    # Fotos de artistas y logos de empresas (tablas foto_usuario / logo_empresa)
    # ------------------------------------------------------------------
    FOTO_MAX = 2 * 1024 * 1024
    FOTO_TABLAS = {"usuario": ("foto_usuario", "usuario_id"), "empresa": ("logo_empresa", "empresa_id")}

    def tipo_imagen(b):
        """Tipo MIME según los primeros bytes (no se confía en el nombre ni en el tipo que dice el navegador)."""
        if b.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if b.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if b[:6] in (b"GIF87a", b"GIF89a"):
            return "image/gif"
        if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
            return "image/webp"
        return None

    def guardar_foto(tipo, oid, etiqueta):
        f = request.files.get("foto")
        if not f:
            raise Aviso(f"Elige {etiqueta} para subir.")
        datos = f.read(FOTO_MAX + 1)
        if len(datos) > FOTO_MAX:
            raise Aviso("La imagen pesa más de 2 MB. Elige una más liviana.")
        mime = tipo_imagen(datos)
        if not mime:
            raise Aviso("Formato no válido: usa una imagen PNG, JPG, GIF o WEBP.")
        tabla, col = FOTO_TABLAS[tipo]
        q(f"""INSERT INTO {tabla} ({col}, tipo, datos) VALUES (%(id)s, %(t)s, %(d)s)
              AS nuevo ON DUPLICATE KEY UPDATE tipo = nuevo.tipo, datos = nuevo.datos""",
          id=oid, t=mime, d=datos)
        return jsonify(ok=True)

    def quitar_foto(tipo, oid):
        tabla, col = FOTO_TABLAS[tipo]
        q(f"DELETE FROM {tabla} WHERE {col} = %(id)s", id=oid)
        return jsonify(ok=True)

    @app.get("/api/foto/<tipo>/<oid>")
    def ver_foto(tipo, oid):
        if tipo not in FOTO_TABLAS:
            return Response(status=404)
        tabla, col = FOTO_TABLAS[tipo]
        r = q(f"SELECT tipo, datos, UNIX_TIMESTAMP(actualizada) AS v FROM {tabla} WHERE {col} = %(id)s", id=oid)
        if not r:
            return Response(status=404)
        resp = Response(bytes(r[0]["datos"]), mimetype=r[0]["tipo"])
        resp.headers["Cache-Control"] = "private, max-age=300"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.set_etag(f"{oid}-{int(r[0]['v'])}")
        return resp.make_conditional(request)

    @app.post("/api/u/foto")
    def u_foto():
        return guardar_foto("usuario", yo(), "una foto")

    @app.post("/api/u/foto/quitar")
    def u_foto_quitar():
        return quitar_foto("usuario", yo())

    @app.post("/api/e/logo")
    def e_logo():
        return guardar_foto("empresa", yo(), "un logo")

    @app.post("/api/e/logo/quitar")
    def e_logo_quitar():
        return quitar_foto("empresa", yo())

    # ------------------------------------------------------------------
    # Notificaciones (tabla notificacion; las crean triggers y sp_invitar_candidato)
    # ------------------------------------------------------------------
    def marcar_leidas(para, col):
        d = body()
        if d.get("todas"):
            q(f"UPDATE notificacion SET leida = TRUE WHERE para = %(p)s AND {col} = %(id)s AND NOT leida", p=para, id=yo())
        else:
            q(f"UPDATE notificacion SET leida = TRUE WHERE id = %(n)s AND para = %(p)s AND {col} = %(id)s",
              n=d.get("id"), p=para, id=yo())
        return jsonify(ok=True)

    def no_leidas(para, col):
        return q(f"SELECT COUNT(*) AS n FROM notificacion WHERE para = %(p)s AND {col} = %(id)s AND NOT leida",
                 p=para, id=yo())[0]["n"]

    @app.get("/api/u/notificaciones")
    def u_notificaciones():
        rows = q("""SELECT n.id, n.tipo, n.mensaje, n.fecha, n.leida, n.oferta_id, n.empresa_id,
                           e.nombre AS empresa, o.titulo AS oferta,
                           (SELECT p.estado FROM postulacion p
                             WHERE p.usuario_id = n.usuario_id AND p.oferta_id = n.oferta_id) AS estado
                    FROM notificacion n
                    JOIN empresa e ON e.id = n.empresa_id
                    LEFT JOIN oferta o ON o.id = n.oferta_id
                    WHERE n.para = 'usuario' AND n.usuario_id = %(id)s
                    ORDER BY n.fecha DESC, n.id DESC LIMIT 100""", id=yo())
        return jsonify(rows=rows)

    @app.post("/api/u/notificaciones/leer")
    def u_notificaciones_leer():
        return marcar_leidas("usuario", "usuario_id")

    @app.get("/api/e/notificaciones")
    def e_notificaciones():
        rows = q("""SELECT n.id, n.tipo, n.mensaje, n.fecha, n.leida, n.oferta_id, n.usuario_id,
                           u.nombre AS usuario, u.rol, u.ciudad, o.titulo AS oferta,
                           (SELECT p.estado FROM postulacion p
                             WHERE p.usuario_id = n.usuario_id AND p.oferta_id = n.oferta_id) AS estado
                    FROM notificacion n
                    JOIN usuario u ON u.id = n.usuario_id
                    LEFT JOIN oferta o ON o.id = n.oferta_id
                    WHERE n.para = 'empresa' AND n.empresa_id = %(id)s
                    ORDER BY n.fecha DESC, n.id DESC LIMIT 100""", id=yo())
        return jsonify(rows=rows)

    @app.post("/api/e/notificaciones/leer")
    def e_notificaciones_leer():
        return marcar_leidas("empresa", "empresa_id")

    @app.get("/api/e/avisos")
    def e_avisos():
        return jsonify(notificaciones=no_leidas("empresa", "empresa_id"))

    @app.post("/api/e/invitar")
    def e_invitar():
        d = body()
        mi_oferta(d.get("o"))
        r = q("CALL sp_invitar_candidato(%(e)s, %(o)s, %(u)s)", e=yo(), o=d.get("o"), u=d.get("u"))[0]
        return exito("vincular", "¡Invitación enviada!",
                     f"{r['p_nombre']} recibirá una notificación para postularse a tu oferta.")

    @app.get("/api/e/perfil")
    def e_perfil():
        r = q("""SELECT e.nombre, e.tipo, e.ciudad, e.email,
                        EXISTS (SELECT 1 FROM logo_empresa l WHERE l.empresa_id = e.id) AS tiene_logo
                 FROM empresa e WHERE e.id = %(id)s""", id=yo())
        if not r:
            raise Aviso("Tu cuenta ya no existe.")
        return jsonify(perfil=r[0])

    # ==================================================================
    #                           PORTAL USUARIO
    # ==================================================================
    @app.get("/api/u/perfil")
    def u_perfil():
        r = q("""SELECT nombre, rol, ciudad, email,
                        EXISTS (SELECT 1 FROM foto_usuario f WHERE f.usuario_id = usuario.id) AS tiene_foto
                 FROM usuario WHERE id = %(id)s""", id=yo())
        if not r:
            raise Aviso("Tu cuenta ya no existe.")
        conex = q("SELECT COUNT(*) AS n FROM v_conexion_bi WHERE usuario = %(id)s", id=yo())[0]["n"]
        aceptadas = q("""SELECT d.oferta, o.tipo, d.empresa, e.ciudad,
                                CAST(d.fecha AS CHAR) AS fecha, CAST(d.decidido AS CHAR) AS decidido
                         FROM v_postulaciones_detalle d
                         JOIN oferta  o ON o.id = d.oferta_id
                         JOIN empresa e ON e.id = d.empresa_id
                         WHERE d.usuario_id = %(id)s AND d.estado = 'aceptada'
                         ORDER BY d.decidido DESC, d.fecha DESC""", id=yo())
        return jsonify(perfil=r[0], habilidades=habilidades_de([yo()]).get(yo(), []), conexiones=conex,
                       aceptadas=aceptadas,
                       catalogo=[x["h"] for x in q("SELECT nombre AS h FROM habilidad ORDER BY nombre")])

    @app.post("/api/u/perfil")
    def u_perfil_guardar():
        d = body()
        cambios = {k: (d.get(k) or "").strip() for k in ("rol", "ciudad", "email")}
        cambios = {k: x for k, x in cambios.items() if x}
        if not cambios:
            raise Aviso("No escribiste nada para actualizar: completa al menos un campo.", ["ciudad", "email"])
        v.validar(Aviso, ("ciudad", v.ciudad(cambios.get("ciudad"))),
                  ("email", v.email(cambios.get("email"), obligatorio=False)))
        q("""UPDATE usuario SET rol    = COALESCE(%(rol)s, rol),
                                ciudad = COALESCE(%(ciudad)s, ciudad),
                                email  = COALESCE(%(email)s, email)
             WHERE id = %(id)s""",
          id=yo(), rol=cambios.get("rol"), ciudad=cambios.get("ciudad"), email=cambios.get("email"))
        return exito("actualiza", "¡Perfil actualizado!", "Tus cambios se guardaron correctamente.")

    @app.post("/api/u/habilidad")
    def u_habilidad():
        d = body()
        h = (d.get("h") or "").strip()
        v.validar(Aviso, ("h", v.texto(h, "La habilidad", maximo=40)), ("nivel", v.nivel(d.get("nivel", 3))))
        nivel = int(d.get("nivel", 3))
        q("CALL sp_guardar_habilidades(%(id)s, %(items)s)", id=yo(),
          items=json.dumps([{"h": h, "nivel": nivel}], ensure_ascii=False))
        return exito("habilidad", "¡Habilidad guardada!", f"Dominas {h} a nivel {NIVELES[nivel]}.")

    @app.post("/api/u/habilidades")
    def u_habilidades():
        """Guarda varias habilidades de una vez (paso de bienvenida tras crear la cuenta)."""
        items = []
        for it in (body().get("items") or []):
            h = (it.get("h") or "").strip()
            if not h:
                continue
            v.validar(Aviso, ("hp-nueva", v.texto(h, f"La habilidad «{h}»", maximo=40)))
            try:
                n = min(5, max(1, int(it.get("nivel", 3))))
            except (TypeError, ValueError):
                n = 3
            items.append({"h": h, "nivel": n})
        if not items:
            raise Aviso("Elige al menos una habilidad.")
        q("CALL sp_guardar_habilidades(%(id)s, %(items)s)", id=yo(), items=json.dumps(items, ensure_ascii=False))
        return jsonify(ok=True, total=len(items))

    @app.post("/api/u/habilidad/quitar")
    def u_habilidad_quitar():
        q("DELETE FROM usuario_habilidad WHERE usuario_id = %(id)s AND habilidad = %(h)s",
          id=yo(), h=body().get("h"))
        return jsonify(ok=True)

    @app.get("/api/u/ofertas")
    def u_ofertas():
        tiene = {h["nombre"] for h in habilidades_de([yo()]).get(yo(), [])}
        ofertas = q("""SELECT oferta_id AS id, oferta AS titulo, tipo, empresa_id, empresa, ciudad
                       FROM v_ofertas_detalle""")
        reqs = requisitos_de([o["id"] for o in ofertas])
        estados = {r["oid"]: r["estado"] for r in q(
            "SELECT oferta_id AS oid, estado FROM postulacion WHERE usuario_id = %(id)s", id=yo())}
        contactos = {}
        for r in q(f"""SELECT t.empresa_id AS eid, {arr('c.nombre', distinct=True)} AS nombres
                      FROM v_conexion_bi cb
                      JOIN usuario c   ON c.id = cb.contacto
                      JOIN trabaja_en t ON t.usuario_id = cb.contacto
                      WHERE cb.usuario = %(id)s GROUP BY t.empresa_id""", id=yo()):
            contactos[r["eid"]] = r["nombres"]
        for o in ofertas:
            o["requisitos"] = reqs.get(o["id"], [])
            o["compat"], o["cumples"], o["faltan"] = compat(o["requisitos"], tiene)
            o["contactos"] = contactos.get(o["empresa_id"], [])
            o["estado"] = estados.get(o["id"])
        ofertas.sort(key=lambda o: (-o["compat"], -len(o["contactos"]), o["titulo"] or ""))
        return jsonify(ofertas=ofertas, tengo_habilidades=bool(tiene))

    @app.post("/api/u/postular")
    def u_postular():
        o = body().get("o")
        r = q("SELECT titulo AS t FROM oferta WHERE id = %(o)s", o=o)
        if not r:
            raise Aviso("Esa oferta ya no está disponible.")
        q("""INSERT INTO postulacion (usuario_id, oferta_id) VALUES (%(u)s, %(o)s)
             ON DUPLICATE KEY UPDATE usuario_id = usuario_id""", u=yo(), o=o)
        return exito("postular", "¡Postulación enviada!", f"Te postulaste a '{r[0]['t']}'. La empresa la revisará.")

    @app.post("/api/u/retirar")
    def u_retirar():
        q("""DELETE FROM postulacion
             WHERE usuario_id = %(u)s AND oferta_id = %(o)s AND estado = 'enviada'""",
          u=yo(), o=body().get("o"))
        return jsonify(ok=True)

    @app.get("/api/u/postulaciones")
    def u_postulaciones():
        return jsonify(rows=q("""SELECT oferta_id, oferta, empresa, CAST(fecha AS CHAR) AS fecha, estado
                                 FROM v_postulaciones_detalle WHERE usuario_id = %(id)s
                                 ORDER BY v_postulaciones_detalle.fecha DESC, oferta""", id=yo()))

    def mias_conexiones():
        return q("""SELECT c.id, c.nombre, c.rol, c.ciudad
                    FROM v_conexion_bi cb JOIN usuario c ON c.id = cb.contacto
                    WHERE cb.usuario = %(id)s ORDER BY c.nombre""", id=yo())

    @app.get("/api/u/personas")
    def u_personas():
        busca = (request.args.get("q") or "").strip().lower()
        sug = q(f"""SELECT r.id, r.nombre, r.rol, r.ciudad,
                          COALESCE(r.ciudad = u.ciudad, false) AS misma_ciudad,
                          COALESCE((SELECT {arr('cu.nombre', distinct=True)}
                                      FROM v_conexion_bi a
                                      JOIN v_conexion_bi b ON b.usuario = a.contacto AND b.contacto = r.id
                                      JOIN usuario cu ON cu.id = a.contacto
                                     WHERE a.usuario = u.id), JSON_ARRAY()) AS via,
                          COALESCE((SELECT {arr('uh.habilidad', distinct=True)}
                                      FROM usuario_habilidad uh
                                     WHERE uh.usuario_id = r.id
                                       AND NOT EXISTS (SELECT 1 FROM usuario_habilidad x
                                                        WHERE x.usuario_id = u.id AND x.habilidad = uh.habilidad)),
                                   JSON_ARRAY()) AS complementarias
                   FROM usuario u, usuario r
                   WHERE u.id = %(id)s AND r.id <> u.id
                     AND NOT EXISTS (SELECT 1 FROM v_conexion_bi x WHERE x.usuario = u.id AND x.contacto = r.id)""",
                 id=yo())
        recibidas = q(f"""SELECT r.id, r.nombre, r.rol, r.ciudad, CAST(s.fecha AS CHAR) AS fecha,
                                COALESCE((SELECT {arr('cu.nombre', distinct=True)}
                                            FROM v_conexion_bi a
                                            JOIN v_conexion_bi b ON b.usuario = a.contacto AND b.contacto = r.id
                                            JOIN usuario cu ON cu.id = a.contacto
                                           WHERE a.usuario = %(id)s), JSON_ARRAY()) AS via
                         FROM solicitud_conexion s JOIN usuario r ON r.id = s.de
                         WHERE s.para = %(id)s ORDER BY s.fecha DESC, r.nombre""", id=yo())
        enviadas = q("""SELECT r.id, r.nombre, r.rol, r.ciudad, CAST(s.fecha AS CHAR) AS fecha
                        FROM solicitud_conexion s JOIN usuario r ON r.id = s.para
                        WHERE s.de = %(id)s ORDER BY s.fecha DESC, r.nombre""", id=yo())
        pendientes = {x["id"] for x in recibidas} | {x["id"] for x in enviadas}
        sug = [s for s in sug if s["id"] not in pendientes]
        sug.sort(key=lambda s: (-len(s["via"]), -len(s["complementarias"]), not s["misma_ciudad"], s["nombre"]))
        if busca:
            # Busca por nombre, rol, ciudad o cualquier habilidad de la persona
            habs = habilidades_de([s["id"] for s in sug])
            def coincide(s):
                campos = [s["nombre"], s["rol"], s["ciudad"]] + [h["nombre"] for h in habs.get(s["id"], [])]
                return all(any(t in (c or "").lower() for c in campos) for t in busca.split())
            sug = [s for s in sug if coincide(s)]
            return jsonify(sugeridos=sug[:100], conexiones=mias_conexiones(), recibidas=recibidas,
                           enviadas=enviadas, busqueda=busca)
        return jsonify(sugeridos=sug[:40], conexiones=mias_conexiones(), recibidas=recibidas, enviadas=enviadas)

    # ------------------------------------------------------------------
    # Solicitudes de conexion (tabla solicitud_conexion) y chat (tabla mensaje).
    # El chat solo existe entre conectados: lo garantiza el trigger trg_mensaje_validar.
    # ------------------------------------------------------------------
    @app.post("/api/u/conectar")
    def u_conectar():
        """Ya no conecta directo: envia una solicitud que la otra persona debe aceptar."""
        b = body().get("b")
        r = q("CALL sp_solicitar_conexion(%(a)s, %(b)s)", a=yo(), b=b)[0]
        nombre = r["p_nombre"]
        if r["p_resultado"] == "conectados":
            return exito("conectar", "¡Conexión exitosa!",
                         f"{nombre} ya te había enviado una solicitud: ahora están conectados y pueden chatear.")
        return exito("conectar", "¡Solicitud enviada!",
                     f"{nombre} recibirá tu solicitud. Cuando la acepte, se abrirá el chat entre ustedes.")

    @app.post("/api/u/solicitud/responder")
    def u_solicitud_responder():
        d = body()
        de, acepta = d.get("de"), bool(d.get("aceptar"))
        r = q("CALL sp_responder_solicitud(%(de)s, %(p)s, %(a)s)", de=de, p=yo(), a=acepta)[0]
        return jsonify(ok=True, aceptada=acepta, id=de, nombre=r["p_nombre"])

    @app.post("/api/u/solicitud/cancelar")
    def u_solicitud_cancelar():
        q("DELETE FROM solicitud_conexion WHERE de = %(a)s AND para = %(b)s", a=yo(), b=body().get("b"))
        return jsonify(ok=True)

    @app.get("/api/u/avisos")
    def u_avisos():
        """Contadores ligeros para las insignias de las pestanas (se consultan cada pocos segundos)."""
        sol = q("SELECT COUNT(*) AS n FROM solicitud_conexion WHERE para = %(id)s", id=yo())[0]["n"]
        sin = q("SELECT COUNT(*) AS n FROM mensaje WHERE para = %(id)s AND NOT leido", id=yo())[0]["n"]
        con = q("SELECT COUNT(*) AS n FROM v_conexion_bi WHERE usuario = %(id)s", id=yo())[0]["n"]
        # Postulaciones que la empresa aceptó y que la persona todavía no ha visto
        acep = q("""SELECT oferta_id, oferta, empresa, email
                    FROM v_postulaciones_detalle
                    WHERE usuario_id = %(id)s AND estado = 'aceptada' AND NOT avisada
                    ORDER BY decidido DESC""", id=yo())
        return jsonify(solicitudes=sol, sin_leer=sin, conexiones=con, aceptaciones=acep,
                       notificaciones=no_leidas("usuario", "usuario_id"))

    @app.post("/api/u/aceptacion/visto")
    def u_aceptacion_visto():
        q("UPDATE postulacion SET avisada = TRUE WHERE usuario_id = %(u)s AND oferta_id = %(o)s",
          u=yo(), o=body().get("o"))
        return jsonify(ok=True)

    # ---------------------------- chat ----------------------------
    @app.get("/api/u/chats")
    def u_chats():
        rows = q("""SELECT c.id, c.nombre, c.rol, c.ciudad,
                           lm.texto AS ultimo, lm.ts AS ts, (lm.de = %(id)s) AS ultimo_mio,
                           (SELECT COUNT(*) FROM mensaje m
                             WHERE m.de = c.id AND m.para = %(id)s AND NOT m.leido) AS sin_leer
                    FROM v_conexion_bi cb
                    JOIN usuario c ON c.id = cb.contacto
                    LEFT JOIN LATERAL (SELECT m.texto, m.ts, m.de FROM mensaje m
                                        WHERE (m.de = %(id)s AND m.para = c.id) OR (m.de = c.id AND m.para = %(id)s)
                                        ORDER BY m.ts DESC, m.id DESC LIMIT 1) lm ON TRUE
                    WHERE cb.usuario = %(id)s""", id=yo())
        rows.sort(key=lambda r: (-(r["ts"] or 0), (r["nombre"] or "").lower()))
        return jsonify(rows=rows)

    @app.get("/api/u/chat")
    def u_chat():
        con = request.args.get("con")
        otro = q("""SELECT c.nombre AS n, c.rol, c.ciudad
                    FROM v_conexion_bi cb JOIN usuario c ON c.id = cb.contacto
                    WHERE cb.usuario = %(a)s AND cb.contacto = %(b)s""", a=yo(), b=con)
        if not otro:
            raise Aviso("Solo puedes chatear con personas con las que ya estás conectado.")
        q("UPDATE mensaje SET leido = TRUE WHERE de = %(c)s AND para = %(id)s AND NOT leido", c=con, id=yo())
        msgs = q("""SELECT id, texto, ts, (de = %(id)s) AS mio
                    FROM mensaje
                    WHERE (de = %(id)s AND para = %(c)s) OR (de = %(c)s AND para = %(id)s)
                    ORDER BY ts DESC, id DESC LIMIT 200""", id=yo(), c=con)
        msgs.reverse()
        return jsonify(con=otro[0], mensajes=msgs)

    @app.post("/api/u/chat/enviar")
    def u_chat_enviar():
        d = body()
        con = d.get("con")
        texto = (d.get("texto") or "").strip()
        if not texto:
            raise Aviso("Escribe un mensaje antes de enviar.", ["texto"])
        if len(texto) > 500:
            raise Aviso(f"El mensaje es muy largo ({len(texto)} caracteres): el máximo es 500.", ["texto"])
        # el trigger trg_mensaje_validar comprueba (otra vez, en la base) que esten conectados
        q("INSERT INTO mensaje (id, de, para, texto) VALUES (%(id)s, %(a)s, %(b)s, %(t)s)",
          id=new_id("M"), a=yo(), b=con, t=texto)
        return jsonify(ok=True)

    @app.get("/api/u/empresas")
    def u_empresas():
        emp = q(f"""SELECT e.id, e.nombre, e.tipo, e.ciudad,
                          COALESCE((SELECT {arr('c.nombre', distinct=True)}
                                      FROM v_conexion_bi cb
                                      JOIN trabaja_en t ON t.usuario_id = cb.contacto
                                      JOIN usuario c    ON c.id = cb.contacto
                                     WHERE cb.usuario = %(id)s AND t.empresa_id = e.id), JSON_ARRAY()) AS contactos,
                          fn_distancia(CONCAT('usuario:', %(id)s), CONCAT('empresa:', e.id), 6, FALSE) AS saltos
                   FROM empresa e""", id=yo())
        tiene = {h["nombre"] for h in habilidades_de([yo()]).get(yo(), [])}
        ofertas = q("SELECT empresa_id AS eid, oferta_id AS oid, oferta AS t FROM v_ofertas_detalle")
        reqs = requisitos_de([o["oid"] for o in ofertas])
        por_emp = {}
        for o in ofertas:
            pct = compat(reqs.get(o["oid"], []), tiene)[0]
            por_emp.setdefault(o["eid"], []).append((pct, o["t"]))
        for e in emp:
            lst = sorted(por_emp.get(e["id"], []), reverse=True)
            e["ofertas"] = len(lst)
            e["mejor_compat"] = lst[0][0] if lst else 0
            e["mejor_oferta"] = lst[0][1] if lst else None
        emp.sort(key=lambda e: (-len(e["contactos"]), -e["mejor_compat"],
                                e["saltos"] if e["saltos"] is not None else 99, e["nombre"] or ""))
        return jsonify(rows=emp)

    # ------------------------------------------------------------------
    # Perfiles consultables: un artista ve a otros artistas y a las empresas;
    # una empresa ve a los artistas. El correo de un artista es privado: solo lo ve
    # quien está conectado con él, una empresa con la que ya hay una postulación o
    # invitación, o el administrador.
    # ------------------------------------------------------------------
    @app.get("/api/ver/usuario/<uid>")
    def ver_usuario(uid):
        rol, yo_id = session.get("rol"), yo()
        r = q("""SELECT u.id, u.nombre, u.rol, u.ciudad, u.email,
                        EXISTS (SELECT 1 FROM foto_usuario f WHERE f.usuario_id = u.id) AS tiene_foto
                 FROM usuario u WHERE u.id = %(id)s""", id=uid)
        if not r:
            raise Aviso("Esa persona ya no existe.")
        p = r[0]
        habs = habilidades_de([uid]).get(uid, [])
        out = dict(
            id=p["id"], nombre=p["nombre"], rol=p["rol"], ciudad=p["ciudad"], tiene_foto=bool(p["tiene_foto"]),
            habilidades=habs,
            conexiones=q("SELECT COUNT(*) AS n FROM v_conexion_bi WHERE usuario = %(id)s", id=uid)[0]["n"],
            trabajo=q("""SELECT e.id, e.nombre, t.cargo FROM trabaja_en t JOIN empresa e ON e.id = t.empresa_id
                         WHERE t.usuario_id = %(id)s ORDER BY e.nombre""", id=uid),
            proyectos=q("""SELECT p.nombre, p.tipo, p.anio FROM participacion pa JOIN proyecto p ON p.id = pa.proyecto_id
                           WHERE pa.usuario_id = %(id)s ORDER BY p.anio DESC, p.nombre""", id=uid),
            trayectoria=q("""SELECT d.oferta, d.empresa, o.tipo FROM v_postulaciones_detalle d
                             JOIN oferta o ON o.id = d.oferta_id
                             WHERE d.usuario_id = %(id)s AND d.estado = 'aceptada'
                             ORDER BY d.decidido DESC, d.fecha DESC LIMIT 10""", id=uid),
            relacion=None, en_comun=[], contactos_comunes=[], misma_ciudad=False, mis_ofertas=[])
        ver_email = rol == "admin"
        if rol == "usuario":
            if uid == yo_id:
                rel = "yo"
            elif q("SELECT 1 FROM v_conexion_bi WHERE usuario = %(a)s AND contacto = %(b)s", a=yo_id, b=uid):
                rel = "conectado"
            elif q("SELECT 1 FROM solicitud_conexion WHERE de = %(a)s AND para = %(b)s", a=yo_id, b=uid):
                rel = "enviada"
            elif q("SELECT 1 FROM solicitud_conexion WHERE de = %(b)s AND para = %(a)s", a=yo_id, b=uid):
                rel = "recibida"
            else:
                rel = "ninguna"
            out["relacion"] = rel
            ver_email = rel in ("yo", "conectado")
            if rel != "yo":
                mias = {h["nombre"] for h in habilidades_de([yo_id]).get(yo_id, [])}
                out["en_comun"] = [h["nombre"] for h in habs if h["nombre"] in mias]
                out["contactos_comunes"] = [x["nombre"] for x in q(
                    """SELECT DISTINCT cu.nombre FROM v_conexion_bi a
                       JOIN v_conexion_bi b ON b.usuario = a.contacto AND b.contacto = %(b)s
                       JOIN usuario cu ON cu.id = a.contacto
                       WHERE a.usuario = %(a)s ORDER BY cu.nombre""", a=yo_id, b=uid)]
                mi = q("SELECT ciudad FROM usuario WHERE id = %(id)s", id=yo_id)
                out["misma_ciudad"] = bool(mi and mi[0]["ciudad"] and mi[0]["ciudad"] == p["ciudad"])
        elif rol == "empresa":
            ofs = q("""SELECT o.id, o.titulo,
                              (SELECT x.estado FROM postulacion x WHERE x.usuario_id = %(u)s AND x.oferta_id = o.id) AS estado,
                              EXISTS (SELECT 1 FROM notificacion n WHERE n.para = 'usuario' AND n.tipo = 'invitacion'
                                       AND n.usuario_id = %(u)s AND n.oferta_id = o.id) AS invitado
                       FROM oferta o WHERE o.empresa_id = %(e)s ORDER BY o.titulo""", u=uid, e=yo_id)
            reqs = requisitos_de([o["id"] for o in ofs])
            tiene = {h["nombre"] for h in habs}
            for o in ofs:
                pct, cumple, falta = compat(reqs.get(o["id"], []), tiene)
                o.update(compat=pct, cumple=cumple, faltan=falta, invitado=bool(o["invitado"]))
            out["mis_ofertas"] = ofs
            ver_email = any(o["estado"] or o["invitado"] for o in ofs)
        out["email"] = (p["email"] or None) if ver_email else None
        out["email_oculto"] = (not ver_email) and bool(p["email"])
        return jsonify(perfil=out)

    @app.get("/api/ver/empresa/<eid>")
    def ver_empresa(eid):
        rol, yo_id = session.get("rol"), yo()
        r = q("""SELECT e.id, e.nombre, e.tipo, e.ciudad, e.email,
                        EXISTS (SELECT 1 FROM logo_empresa l WHERE l.empresa_id = e.id) AS tiene_logo
                 FROM empresa e WHERE e.id = %(id)s""", id=eid)
        if not r:
            raise Aviso("Esa empresa ya no existe.")
        e = r[0]
        es_art = rol == "usuario"
        ofs = q("""SELECT o.id, o.titulo, o.tipo, o.descripcion,
                          (SELECT x.estado FROM postulacion x WHERE x.usuario_id = %(u)s AND x.oferta_id = o.id) AS estado
                   FROM oferta o WHERE o.empresa_id = %(id)s ORDER BY o.titulo""",
                id=eid, u=yo_id if es_art else None)
        reqs = requisitos_de([o["id"] for o in ofs])
        tiene = {h["nombre"] for h in habilidades_de([yo_id]).get(yo_id, [])} if es_art else set()
        for o in ofs:
            o["requisitos"] = reqs.get(o["id"], [])
            if es_art:
                pct, cumple, falta = compat(o["requisitos"], tiene)
                o.update(compat=pct, cumple=cumple, faltan=falta)
        out = dict(
            id=e["id"], nombre=e["nombre"], tipo=e["tipo"], ciudad=e["ciudad"], email=e["email"] or None,
            tiene_logo=bool(e["tiene_logo"]), ofertas=ofs,
            equipo=q("""SELECT u.id, u.nombre, u.rol, t.cargo FROM trabaja_en t JOIN usuario u ON u.id = t.usuario_id
                        WHERE t.empresa_id = %(id)s ORDER BY u.nombre""", id=eid),
            aceptados=q("""SELECT COUNT(*) AS n FROM postulacion p JOIN oferta o ON o.id = p.oferta_id
                           WHERE o.empresa_id = %(id)s AND p.estado = 'aceptada'""", id=eid)[0]["n"],
            contactos=[], saltos=None, es_mia=(rol == "empresa" and yo_id == eid))
        if es_art:
            out["contactos"] = [x["nombre"] for x in q(
                """SELECT DISTINCT c.nombre FROM v_conexion_bi cb
                   JOIN trabaja_en t ON t.usuario_id = cb.contacto JOIN usuario c ON c.id = cb.contacto
                   WHERE cb.usuario = %(u)s AND t.empresa_id = %(e)s ORDER BY c.nombre""", u=yo_id, e=eid)]
            out["saltos"] = q("SELECT fn_distancia(CONCAT('usuario:', %(u)s), CONCAT('empresa:', %(e)s), 6, FALSE) AS s",
                              u=yo_id, e=eid)[0]["s"]
        return jsonify(perfil=out)

    # ==================================================================
    #                           PORTAL EMPRESA
    # ==================================================================
    def mi_oferta(oid):
        r = q("SELECT titulo AS t FROM oferta WHERE id = %(o)s AND empresa_id = %(e)s", e=yo(), o=oid)
        if not r:
            raise Aviso("Esa oferta no es de tu empresa.")
        return r[0]["t"]

    @app.get("/api/e/catalogo")
    def e_catalogo():
        return jsonify(habilidades=[x["h"] for x in q("SELECT nombre AS h FROM habilidad ORDER BY nombre")])

    @app.post("/api/e/oferta")
    def portal_e_oferta():
        d = body()
        t = (d.get("titulo") or "").strip()
        v.validar(Aviso, ("titulo", v.texto(t, "El título de la oferta", minimo=3, maximo=100)),
                  ("tipo", v.opcion(d.get("tipo", "concierto"), ("concierto", "sesion", "colaboracion"), "El tipo")),
                  ("descripcion", v.texto(d.get("descripcion"), "La descripción", obligatorio=False, maximo=300)))
        habs = [h.strip() for h in (d.get("habilidades") or []) if h and h.strip()]
        # un solo CALL = una transaccion: se crea la oferta y todos sus requisitos, o nada
        q("CALL sp_publicar_oferta(%(e)s, %(id)s, %(t)s, %(tp)s, %(d)s, %(hs)s)",
          e=yo(), id=new_id("O"), t=t, tp=d.get("tipo", "concierto"),
          d=(d.get("descripcion") or "").strip(), hs=json.dumps(habs, ensure_ascii=False))
        return exito("oferta", "¡Oferta publicada!", f"'{t}' ya es visible para los artistas.")

    @app.post("/api/e/requisito")
    def portal_e_requisito():
        d = body()
        mi_oferta(d.get("o"))
        h = (d.get("h") or "").strip()
        v.validar(Aviso, ("h", v.texto(h, "La habilidad requerida", maximo=40)))
        q("CALL sp_agregar_requisito(%(o)s, %(h)s)", o=d.get("o"), h=h)
        return exito("requisito", "¡Requisito añadido!", f"{h} ahora es requisito de la oferta.")

    @app.post("/api/e/requisito/quitar")
    def e_requisito_quitar():
        d = body()
        mi_oferta(d.get("o"))
        q("DELETE FROM oferta_requisito WHERE oferta_id = %(o)s AND habilidad = %(h)s", o=d.get("o"), h=d.get("h"))
        return jsonify(ok=True)

    @app.post("/api/e/oferta/eliminar")
    def e_oferta_eliminar():
        o = body().get("o")
        mi_oferta(o)
        q("DELETE FROM oferta WHERE id = %(o)s", o=o)      # CASCADE: requisitos y postulaciones
        return exito("eliminar", "Oferta eliminada", "Se borró junto con sus postulaciones.")

    @app.get("/api/e/ofertas")
    def e_ofertas():
        rows = q("""SELECT o.id, o.titulo, o.tipo, o.descripcion,
                           COUNT(p.usuario_id) AS solicitudes,
                           COUNT(CASE WHEN p.estado = 'enviada' THEN 1 END)  AS pendientes,
                           COUNT(CASE WHEN p.estado = 'aceptada' THEN 1 END) AS aceptadas
                    FROM oferta o LEFT JOIN postulacion p ON p.oferta_id = o.id
                    WHERE o.empresa_id = %(e)s
                    GROUP BY o.id ORDER BY o.titulo""", e=yo())
        reqs = requisitos_de([r["id"] for r in rows])
        for r in rows:
            r["requisitos"] = reqs.get(r["id"], [])
        return jsonify(rows=rows)

    @app.get("/api/e/candidatos")
    def e_candidatos():
        oid = request.args.get("o")
        mi_oferta(oid)
        reqs = requisitos_de([oid]).get(oid, [])
        if not reqs:
            return jsonify(rows=[], reqs=[], aviso="Esta oferta aún no tiene habilidades requeridas. "
                                                    "Añádelas para ver candidatos compatibles.")
        cands = q(f"""SELECT u.id, u.nombre, u.rol, u.ciudad, u.email,
                            {arr('r.habilidad')} AS cumple, CAST(SUM(COALESCE(t.nivel, 1)) AS SIGNED) AS nivel_total
                     FROM oferta_requisito r
                     JOIN usuario_habilidad t ON t.habilidad = r.habilidad
                     JOIN usuario u ON u.id = t.usuario_id
                     WHERE r.oferta_id = %(o)s
                     GROUP BY u.id""", o=oid)
        ids = [c["id"] for c in cands] or [""]      # IN () vacío no es válido en SQL
        todas = habilidades_de(ids)
        estado = {r["uid"]: r["estado"] for r in q(
            "SELECT usuario_id AS uid, estado FROM postulacion WHERE oferta_id = %(o)s", o=oid)}
        enemp = {r["uid"]: r["nombres"] for r in q(
            f"""SELECT cb.usuario AS uid, {arr('c.nombre', distinct=True)} AS nombres
               FROM v_conexion_bi cb
               JOIN trabaja_en t ON t.usuario_id = cb.contacto AND t.empresa_id = %(e)s
               JOIN usuario c ON c.id = cb.contacto
               WHERE cb.usuario IN %(ids)s GROUP BY cb.usuario""", e=yo(), ids=ids)}
        invitados = {r["uid"] for r in q(
            """SELECT usuario_id AS uid FROM notificacion
               WHERE para = 'usuario' AND tipo = 'invitacion' AND oferta_id = %(o)s""", o=oid)}
        for c in cands:
            c["invitado"] = c["id"] in invitados
            c["compat"], c["cumple"], c["faltan"] = compat(reqs, set(c["cumple"]))
            c["habilidades"] = todas.get(c["id"], [])
            c["estado"] = estado.get(c["id"])
            c["contactos"] = enemp.get(c["id"], [])
        cands.sort(key=lambda c: (-c["compat"], -c["nivel_total"], -len(c["contactos"]), c["nombre"]))
        return jsonify(rows=cands, reqs=reqs)

    @app.get("/api/e/solicitudes")
    def e_solicitudes():
        oid = request.args.get("o") or None
        if oid:
            mi_oferta(oid)
        rows = q("""SELECT oferta_id, oferta, usuario_id AS uid, usuario AS nombre, rol, ciudad, email,
                           CAST(fecha AS CHAR) AS fecha, estado
                    FROM v_postulaciones_detalle
                    WHERE empresa_id = %(e)s AND (%(o)s IS NULL OR oferta_id = %(o)s)
                    ORDER BY CASE estado WHEN 'enviada' THEN 0 ELSE 1 END,
                             v_postulaciones_detalle.fecha DESC, usuario""", e=yo(), o=oid)
        reqs = requisitos_de(list({r["oferta_id"] for r in rows}))
        todas = habilidades_de(list({r["uid"] for r in rows}))
        for r in rows:
            tiene = {h["nombre"] for h in todas.get(r["uid"], [])}
            r["compat"], r["cumple"], r["faltan"] = compat(reqs.get(r["oferta_id"], []), tiene)
            r["habilidades"] = todas.get(r["uid"], [])
        return jsonify(rows=rows)

    @app.post("/api/e/decidir")
    def e_decidir():
        d = body()
        mi_oferta(d.get("o"))
        estado = d.get("estado")
        if estado not in ESTADOS:
            raise Aviso("Estado no válido.")
        # el procedimiento valida y actualiza; el trigger trg_postulacion_decision fija la fecha de decision
        r = q("CALL sp_decidir_postulacion(%(e)s, %(o)s, %(u)s, %(s)s)",
              e=yo(), o=d.get("o"), u=d.get("u"), s=estado)[0]
        nombre, email = r["p_nombre"], r["p_email"]
        if estado == "aceptada":
            correo = f" ({email})" if email else ""
            return exito("vincular", "¡Candidato elegido!",
                         f"Aceptaste a {nombre}. Le avisaremos que tu empresa lo contactará por correo{correo}.")
        if estado == "rechazada":
            return exito("eliminar", "Solicitud rechazada", f"Rechazaste a {nombre}.")
        return jsonify(ok=True)
