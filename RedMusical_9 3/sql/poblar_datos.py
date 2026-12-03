"""Genera sql/06_seed.sql: datos de prueba representativos para la Red Musical.

Incluye (todo con una semilla fija, asi que el resultado siempre es el mismo):
  - datos base:  8 usuarios (U1-U8), 4 empresas (E1-E4), 3 proyectos (P1-P3), 4 ofertas (O1-O4)
  - 32 usuarios nuevos (40 en total) de 6 ciudades, con rol y habilidades
  - 6 empresas nuevas, 20 habilidades, 9 proyectos y 12 ofertas nuevas
  - alrededor de 100 conexiones entre usuarios (4 comunidades naturales)
  - vinculos laborales, participaciones en proyectos y postulaciones

El script SQL resultante es idempotente (ON DUPLICATE KEY UPDATE sin cambios): se puede ejecutar varias veces.

Uso (solo si quieres regenerar el archivo; el repositorio ya trae 06_seed.sql):
    python sql/poblar_datos.py
La base de datos lo carga sola la primera vez que se crea el contenedor (docker-entrypoint-initdb.d);
para volver a cargarlo sobre una base existente:   docker compose run --rm seed
"""
import os
import random
from collections import Counter

# ---------------------------------------------------------------------
# Datos base
# ---------------------------------------------------------------------
HABILIDADES = [
    ("Ableton Live", "tecnica"), ("Mezcla", "tecnica"), ("Composicion", "tecnica"),
    ("Guitarra", "instrumento"), ("Canto", "instrumento"), ("DJing", "tecnica"),
    ("Masterizacion", "tecnica"), ("FL Studio", "tecnica"),
    ("Bajo", "instrumento"), ("Bateria", "instrumento"), ("Piano", "instrumento"),
    ("Violin", "instrumento"), ("Saxofon", "instrumento"), ("Produccion", "tecnica"),
    ("Edicion de audio", "tecnica"), ("Letras", "tecnica"), ("Arreglos", "tecnica"),
    ("Sonido en vivo", "tecnica"), ("Marketing musical", "gestion"),
    ("Gestion de artistas", "gestion"),
]

EMPRESAS = [
    ("E1", "Sonido Caribe Club", "otro", "Barranquilla"),
    ("E2", "Estudio Magdalena", "estudio", "Barranquilla"),
    ("E3", "Cartagena Jazz Fest", "festival", "Cartagena"),
    ("E4", "Capital Sound Records", "label", "Bogota"),
    ("E5", "Disco Mar Records", "label", "Barranquilla"),
    ("E6", "Estudio Costa Sonora", "estudio", "Santa Marta"),
    ("E7", "Bogota Live Sessions", "estudio", "Bogota"),
    ("E8", "Medellin Sound Lab", "estudio", "Medellin"),
    ("E9", "Cali Salsa Records", "label", "Cali"),
    ("E10", "Festival Cumbia Viva", "festival", "Cartagena"),
]

# empresas por ciudad, para los vinculos laborales
EMPRESAS_CIUDAD = {
    "Barranquilla": ["E1", "E2", "E5"], "Cartagena": ["E3", "E10"], "Santa Marta": ["E6"],
    "Bogota": ["E4", "E7"], "Medellin": ["E8"], "Cali": ["E9"],
}

# usuarios base: id -> (nombre, rol, ciudad, habilidades)
VIEJOS_DATOS = {
    "U1": ("Andrea Molina", "Productora", "Barranquilla", ["Ableton Live", "Mezcla", "Composicion"]),
    "U2": ("Luis Pertuz", "Guitarrista", "Barranquilla", ["Guitarra", "Composicion"]),
    "U3": ("Sofia Lara", "Cantante", "Cartagena", ["Canto", "Composicion"]),
    "U4": ("Mateo Vargas", "DJ", "Bogota", ["DJing", "Ableton Live"]),
    "U5": ("Ricardo Solano", "Ingeniero de sonido", "Barranquilla", ["Mezcla", "Masterizacion", "Ableton Live"]),
    "U6": ("Gabriela Nieto", "Productora", "Bogota", ["FL Studio", "Mezcla", "Ableton Live"]),
    "U7": ("Camilo Sierra", "Compositor", "Cartagena", ["Composicion", "Guitarra", "Canto"]),
    "U8": ("Daniel Ruiz", "DJ", "Barranquilla", ["DJing", "FL Studio"]),
}
VIEJOS = {k: (v[2], set(v[3])) for k, v in VIEJOS_DATOS.items()}
VIEJOS_TRABAJA = [("U5", "E2", "Ingeniero"), ("U8", "E1", "DJ residente"), ("U6", "E4", "Productora")]

VIEJOS_PROYECTOS = [("P1", "Single Ritmo Caribe", "single"), ("P2", "EP Madrugada", "EP"),
                    ("P3", "Album Raices", "album")]
VIEJOS_PARTICIPA = [("U1", "P1"), ("U2", "P1"), ("U5", "P1"), ("U3", "P2"), ("U7", "P2"),
                    ("U4", "P3"), ("U6", "P3"), ("U8", "P3"), ("U1", "P3")]

# (id, titulo, tipo, empresa, habilidades requeridas)
OFERTAS_VIEJAS_DATOS = [
    ("O1", "Productor para EP de pop", "sesion", "E2", ["Ableton Live", "Composicion"]),
    ("O2", "DJ para evento corporativo", "concierto", "E1", ["DJing", "Ableton Live"]),
    ("O3", "Mezcla y masterizacion de album", "sesion", "E4", ["Mezcla", "Masterizacion"]),
    ("O4", "Guitarrista y cantante para banda", "colaboracion", "E3", ["Guitarra", "Canto"]),
]
OFERTAS_VIEJAS = {o[0]: set(o[4]) for o in OFERTAS_VIEJAS_DATOS}

# (nombre, rol, ciudad)
USUARIOS = [
    ("Camila Torres", "Cantante", "Barranquilla"), ("Sebastian Rios", "Productor", "Barranquilla"),
    ("Isabella Charris", "Pianista", "Barranquilla"), ("Nicolas Barros", "Baterista", "Barranquilla"),
    ("Mariana Pacheco", "Compositora", "Barranquilla"), ("Andres Noriega", "Bajista", "Barranquilla"),
    ("Luisa Fernandez", "Manager", "Barranquilla"), ("Jorge Palacio", "DJ", "Barranquilla"),
    ("Santiago Herrera", "Guitarrista", "Cartagena"), ("Valeria Mendoza", "Cantante", "Cartagena"),
    ("Felipe Arrieta", "Otro", "Cartagena"), ("Natalia Gomez", "Productora", "Cartagena"),
    ("Daniel Castillo", "Baterista", "Cartagena"), ("Paula Ospino", "Pianista", "Cartagena"),
    ("Esteban Vergara", "Bajista", "Santa Marta"), ("Juliana Cantillo", "Ingeniera de sonido", "Santa Marta"),
    ("Mauricio Duarte", "Productor", "Bogota"), ("Sara Villamizar", "Cantante", "Bogota"),
    ("Tomas Pardo", "DJ", "Bogota"), ("Laura Beltran", "Compositora", "Bogota"),
    ("Camilo Rojas", "Guitarrista", "Bogota"), ("Alejandra Cruz", "Manager", "Bogota"),
    ("David Salamanca", "Bajista", "Bogota"),
    ("Simon Zapata", "Productor", "Medellin"), ("Manuela Restrepo", "Cantante", "Medellin"),
    ("Juan Pablo Ochoa", "Guitarrista", "Medellin"), ("Catalina Uribe", "Pianista", "Medellin"),
    ("Emmanuel Londono", "Baterista", "Medellin"),
    ("Karen Caicedo", "Cantante", "Cali"), ("Brayan Mosquera", "DJ", "Cali"),
    ("Daniela Lenis", "Productora", "Cali"), ("Oscar Banguera", "Otro", "Cali"),
]

HABILIDADES_ROL = {
    "Productor": ["Produccion", "Ableton Live", "FL Studio", "Mezcla", "Arreglos"],
    "Productora": ["Produccion", "Ableton Live", "FL Studio", "Mezcla", "Arreglos"],
    "DJ": ["DJing", "Ableton Live", "FL Studio"],
    "Cantante": ["Canto", "Letras", "Composicion"],
    "Guitarrista": ["Guitarra", "Composicion", "Arreglos"],
    "Compositora": ["Composicion", "Letras", "Piano", "Arreglos"],
    "Ingeniera de sonido": ["Mezcla", "Masterizacion", "Sonido en vivo", "Edicion de audio"],
    "Baterista": ["Bateria", "Arreglos"],
    "Bajista": ["Bajo", "Arreglos"],
    "Pianista": ["Piano", "Arreglos", "Composicion"],
    "Manager": ["Gestion de artistas", "Marketing musical"],
    "Otro": ["Saxofon", "Violin", "Arreglos"],
}

CARGO_ROL = {
    "Productor": "Productor", "Productora": "Productora", "DJ": "DJ residente", "Cantante": "Artista",
    "Guitarrista": "Guitarrista de sesion", "Compositora": "Compositora",
    "Ingeniera de sonido": "Ingeniera", "Baterista": "Baterista de sesion",
    "Bajista": "Bajista de sesion", "Pianista": "Pianista", "Manager": "Manager",
    "Otro": "Musico de sesion",
}

CLUSTER_CIUDAD = {"Barranquilla": 0, "Cartagena": 1, "Santa Marta": 1, "Bogota": 2,
                  "Medellin": 3, "Cali": 3}

PROYECTOS = [
    ("P4", "Single Brisa Caribe", "single"), ("P5", "EP Noches de Neon", "EP"),
    ("P6", "Album Cumbia Futurista", "album"), ("P7", "Single Rio Abajo", "single"),
    ("P8", "EP Sonidos del Magdalena", "EP"), ("P9", "Album Cafe y Vinilo", "album"),
    ("P10", "Single Marea Roja", "single"), ("P11", "EP Latidos de Ciudad", "EP"),
    ("P12", "Album Salsa Digital", "album"),
]

# (id, titulo, tipo, empresa, habilidades requeridas)
OFERTAS = [
    ("O5", "Productor para album de cumbia", "sesion", "E5", ["Produccion", "FL Studio"]),
    ("O6", "Ingeniero de sonido para festival", "concierto", "E10", ["Sonido en vivo", "Mezcla"]),
    ("O7", "Baterista para gira nacional", "concierto", "E4", ["Bateria"]),
    ("O8", "Bajista para sesion de estudio", "sesion", "E6", ["Bajo", "Arreglos"]),
    ("O9", "Pianista para disco de salsa", "sesion", "E9", ["Piano", "Arreglos"]),
    ("O10", "Cantante para jingle publicitario", "colaboracion", "E7", ["Canto", "Letras"]),
    ("O11", "DJ residente para club", "concierto", "E1", ["DJing", "Ableton Live"]),
    ("O12", "Compositor para banda sonora", "colaboracion", "E8", ["Composicion", "Piano"]),
    ("O13", "Manager de artistas emergentes", "colaboracion", "E5",
     ["Gestion de artistas", "Marketing musical"]),
    ("O14", "Editor de audio para podcast musical", "sesion", "E2", ["Edicion de audio", "Mezcla"]),
    ("O15", "Violinista para cuarteto de cuerdas", "concierto", "E3", ["Violin"]),
    ("O16", "Saxofonista para festival de jazz", "concierto", "E10", ["Saxofon"]),
]


def correo(nombre):
    return nombre.lower().replace(" ", ".") + "@mail.com"


# ---------------------------------------------------------------------
# Generacion (sin base de datos: se puede probar sola)
# ---------------------------------------------------------------------
def generar(seed=2026):
    rnd = random.Random(seed)
    usuarios, tiene, trabaja, participa = [], [], [], []
    ciudad_de = {k: v[0] for k, v in VIEJOS.items()}
    habs_de = {k: set(v[1]) for k, v in VIEJOS.items()}

    for i, (nombre, rol, ciudad) in enumerate(USUARIOS):
        uid = f"U{9 + i}"
        usuarios.append({"id": uid, "nombre": nombre, "rol": rol, "ciudad": ciudad,
                         "email": correo(nombre)})
        ciudad_de[uid] = ciudad
        pool = HABILIDADES_ROL[rol]
        elegidas = rnd.sample(pool, rnd.randint(2, min(4, len(pool))) if len(pool) > 2 else len(pool))
        habs_de[uid] = set(elegidas)
        for j, h in enumerate(elegidas):
            tiene.append({"u": uid, "h": h, "nivel": rnd.randint(4, 5) if j == 0 else rnd.randint(2, 5)})
        if rnd.random() < 0.65:
            trabaja.append({"u": uid, "e": rnd.choice(EMPRESAS_CIUDAD[ciudad]), "cargo": CARGO_ROL[rol]})

    ids = list(ciudad_de)
    cluster = {u: CLUSTER_CIUDAD[ciudad_de[u]] for u in ids}

    # conexiones: densas dentro de cada ciudad/region, pocas entre regiones
    pares = set()
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if rnd.random() < (0.5 if cluster[a] == cluster[b] else 0.03):
                pares.add((a, b))
    grado = Counter()
    for a, b in pares:
        grado[a] += 1
        grado[b] += 1
    for u in ids:                         # que nadie quede con menos de 3 contactos
        while grado[u] < 3:
            v = rnd.choice([x for x in ids if x != u and cluster[x] == cluster[u]])
            par = tuple(sorted((u, v), key=ids.index))
            if par not in pares:
                pares.add(par)
                grado[u] += 1
                grado[v] += 1
    conexiones = [{"a": a, "b": b, "desde": rnd.randint(2023, 2026)} for a, b in sorted(pares)]

    # proyectos: 3-5 integrantes de una region, a veces uno de otra
    for pid, _, _ in PROYECTOS:
        reg = rnd.randint(0, 3)
        miembros = rnd.sample([u for u in ids if cluster[u] == reg], rnd.randint(3, 5))
        if rnd.random() < 0.3:
            miembros.append(rnd.choice([u for u in ids if cluster[u] != reg]))
        participa += [{"u": u, "p": pid} for u in dict.fromkeys(miembros)]

    # postulaciones: usuarios con al menos una habilidad que pide la oferta
    req = dict(OFERTAS_VIEJAS)
    req.update({o[0]: set(o[4]) for o in OFERTAS})
    postula = []
    for oid, reqs in req.items():
        for u in ids:
            if habs_de[u] & reqs and rnd.random() < 0.15:
                postula.append({"u": u, "o": oid,
                                "fecha": f"2026-11-0{rnd.randint(1, 7)}",
                                "estado": rnd.choice(["enviada", "enviada", "en revision", "aceptada"])})

    return {"usuarios": usuarios, "tiene": tiene, "trabaja": trabaja, "participa": participa,
            "conexiones": conexiones, "postula": postula}


# ---------------------------------------------------------------------
# Emision del script SQL
# ---------------------------------------------------------------------
def lit(x):
    """Literal SQL seguro."""
    if x is None:
        return "NULL"
    if isinstance(x, (int, float)):
        return str(x)
    return "'" + str(x).replace("'", "''") + "'"


def insertar(tabla, columnas, filas, conflicto=None):
    """INSERT de varias filas. Si la fila ya existe (clave duplicada) no hace nada:
    `ON DUPLICATE KEY UPDATE col = col` (a diferencia de INSERT IGNORE, no oculta otros errores)."""
    if not filas:
        return ""
    conflicto = conflicto or f"ON DUPLICATE KEY UPDATE {columnas[0]} = {columnas[0]}"
    vals = ",\n".join("    (" + ", ".join(lit(c) for c in f) + ")" for f in filas)
    return f"INSERT INTO {tabla} ({', '.join(columnas)}) VALUES\n{vals}\n{conflicto};\n\n"


def generar_sql(d):
    """Convierte los datos generados en un script SQL idempotente."""
    pass_usuarios = [(i, v[0], v[1], v[2], correo(v[0])) for i, v in VIEJOS_DATOS.items()]
    pass_usuarios += [(u["id"], u["nombre"], u["rol"], u["ciudad"], u["email"]) for u in d["usuarios"]]

    tiene = [(i, h, 5 if j == 0 else 3 + (j % 3)) for i, v in VIEJOS_DATOS.items() for j, h in enumerate(v[3])]
    tiene += [(t["u"], t["h"], t["nivel"]) for t in d["tiene"]]

    ofertas = OFERTAS_VIEJAS_DATOS + OFERTAS
    proyectos = VIEJOS_PROYECTOS + PROYECTOS

    out = ["""-- =====================================================================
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

"""]
    out.append(insertar("habilidad", ["nombre", "categoria"], HABILIDADES))
    out.append(insertar("empresa", ["id", "nombre", "tipo", "ciudad"], EMPRESAS))
    out.append(insertar("usuario", ["id", "nombre", "rol", "ciudad", "email"], pass_usuarios))
    out.append(insertar("proyecto", ["id", "nombre", "tipo", "anio"], [(i, n, t, 2026) for i, n, t in proyectos]))
    out.append(insertar("oferta", ["id", "empresa_id", "titulo", "tipo"],
                        [(i, e, t, tp) for i, t, tp, e, _ in ofertas]))
    out.append(insertar("oferta_requisito", ["oferta_id", "habilidad"],
                        [(o[0], h) for o in ofertas for h in o[4]]))
    out.append(insertar("usuario_habilidad", ["usuario_id", "habilidad", "nivel"], tiene))
    out.append(insertar("trabaja_en", ["usuario_id", "empresa_id", "cargo"],
                        VIEJOS_TRABAJA + [(t["u"], t["e"], t["cargo"]) for t in d["trabaja"]]))
    out.append(insertar("participacion", ["usuario_id", "proyecto_id"],
                        VIEJOS_PARTICIPA + [(p["u"], p["p"]) for p in d["participa"]]))
    # el trigger trg_conexion_canonica ordena cada pareja (menor, mayor)
    out.append(insertar("conexion", ["usuario_a", "usuario_b", "desde"],
                        [(c["a"], c["b"], c["desde"]) for c in d["conexiones"]]))
    out.append(insertar("postulacion", ["usuario_id", "oferta_id", "fecha", "estado", "decidido"],
                        [(p["u"], p["o"], p["fecha"], p["estado"],
                          p["fecha"] if p["estado"] in ("aceptada", "rechazada") else None)
                         for p in d["postula"]]))
    out.append("""SET @auditoria_off = 0;
SET @notificaciones_off = 0;

COMMIT;
""")
    return "".join(out)


def main():
    destino = os.path.join(os.path.dirname(os.path.abspath(__file__)), "06_seed.sql")
    datos = generar()
    with open(destino, "w", encoding="utf-8") as f:
        f.write(generar_sql(datos))
    print(f"Listo: {destino}")
    print(f"  usuarios {len(USUARIOS) + len(VIEJOS_DATOS)}, empresas {len(EMPRESAS)}, "
          f"ofertas {len(OFERTAS) + len(OFERTAS_VIEJAS_DATOS)}, conexiones {len(datos['conexiones'])}, "
          f"postulaciones {len(datos['postula'])}")


if __name__ == "__main__":
    main()
