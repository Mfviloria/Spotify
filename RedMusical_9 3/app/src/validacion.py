"""Validaciones de formularios con mensajes que dicen QUE se ingreso mal.

Cada validador devuelve None si el dato esta bien, o un texto explicando el problema.
`validar(Aviso, (campo, error), ...)` junta todos los errores y lanza un unico Aviso;
`campo` es el nombre del dato en el JSON (el navegador lo usa para marcar la casilla en rojo).
"""
import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s.]{2,}$")
LETRAS_RE = re.compile(r"^[^\W\d_]+(?:[ .'’\-][^\W\d_]+)*\.?$", re.UNICODE)   # solo letras, espacios . ' -
LIBRE_RE = re.compile(r"^[^<>{}\[\]\\|^`~]+$")                                  # texto libre sin simbolos raros


def _s(v):
    return (v or "").strip() if isinstance(v, str) else ("" if v is None else str(v).strip())


def _largo(v, etiqueta, minimo, maximo):
    if len(v) < minimo:
        return f"{etiqueta} es muy corto («{v}»): escribe al menos {minimo} caracteres."
    if len(v) > maximo:
        return f"{etiqueta} es muy largo ({len(v)} caracteres): el máximo es {maximo}."
    return None


def persona(v, etiqueta="El nombre", obligatorio=True):
    """Nombre de persona: solo letras, espacios, punto, apostrofe y guion."""
    v = _s(v)
    if not v:
        return f"{etiqueta} es obligatorio." if obligatorio else None
    if any(c.isdigit() for c in v):
        return f"{etiqueta} no puede tener números («{v}»)."
    if not LETRAS_RE.match(v):
        return f"{etiqueta} tiene símbolos no permitidos («{v}»). Usa solo letras y espacios."
    return _largo(v, etiqueta, 2, 60)


def texto(v, etiqueta, obligatorio=True, minimo=2, maximo=80):
    """Texto libre (empresa, oferta, proyecto, habilidad...): al menos una letra y sin simbolos raros."""
    v = _s(v)
    if not v:
        return f"{etiqueta} es obligatorio." if obligatorio else None
    if not any(c.isalpha() for c in v):
        return f"{etiqueta} debe incluir letras («{v}» no es válido)."
    if not LIBRE_RE.match(v):
        return f"{etiqueta} tiene símbolos no permitidos («{v}»)."
    return _largo(v, etiqueta, minimo, maximo)


def ciudad(v, obligatorio=False):
    v = _s(v)
    if not v:
        return "La ciudad es obligatoria." if obligatorio else None
    if any(c.isdigit() for c in v):
        return f"La ciudad no puede tener números («{v}»)."
    if not LETRAS_RE.match(v):
        return f"La ciudad tiene símbolos no permitidos («{v}»). Usa solo letras y espacios."
    return _largo(v, "La ciudad", 2, 60)


def email(v, obligatorio=True):
    v = _s(v)
    if not v:
        return "El correo es obligatorio." if obligatorio else None
    if " " in v:
        return f"El correo «{v}» no puede tener espacios."
    if "@" not in v:
        return f"El correo «{v}» no es válido: le falta el @ (ej: nombre@correo.com)."
    if not EMAIL_RE.match(v):
        return f"El correo «{v}» no es válido: revisa el dominio (ej: nombre@correo.com)."
    return None


def clave(v, minimo=6):
    v = v or ""
    if not v:
        return "La contraseña es obligatoria."
    if len(v) < minimo:
        return f"La contraseña es muy corta ({len(v)} caracteres): debe tener al menos {minimo}."
    return None


def opcion(v, permitidos, etiqueta):
    if v not in permitidos:
        return f"{etiqueta} «{_s(v)}» no es válido. Opciones: {', '.join(map(str, permitidos))}."
    return None


def elegido(v, etiqueta):
    return None if _s(v) else f"Selecciona {etiqueta}."


def nivel(v):
    try:
        n = int(v)
    except (TypeError, ValueError):
        return f"El nivel «{_s(v)}» no es válido: debe ser un número del 1 al 5."
    return None if 1 <= n <= 5 else f"El nivel {n} está fuera de rango: debe ser del 1 al 5."


def validar(Aviso, *checks):
    """checks: pares (campo, error|None). Lanza Aviso con todos los errores encontrados."""
    malos = [(c, m) for c, m in checks if m]
    if not malos:
        return
    msg = malos[0][1] if len(malos) == 1 else "Revisa estos datos:\n" + "\n".join(f"• {m}" for _, m in malos)
    raise Aviso(msg, [c for c, _ in malos])
