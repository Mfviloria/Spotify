"""Acceso a MySQL: configuración, pool de conexiones y utilidades de SQL.

PyMySQL no trae pool, así que aquí hay uno mínimo (cola + semáforo) seguro para hilos:
gunicorn corre varios hilos por proceso y cada consulta toma una conexión, la usa y la devuelve.
Cada consulta (o CALL) es una transacción: COMMIT si termina bien, ROLLBACK si falla.
"""
import json
import os
import queue
import threading
from contextlib import contextmanager

import pymysql
from pymysql.constants import FIELD_TYPE
from pymysql.cursors import DictCursor

# Dentro de Docker el host es el nombre del servicio de la base de datos: "db".
DB = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "database": os.getenv("MYSQL_DATABASE", "redmusical"),
    "user": os.getenv("MYSQL_USER", "redmusical"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
}
# Base remota (Aiven, Railway...): casi todas exigen conexion cifrada.
#   MYSQL_SSL_CA=/ruta/ca.pem -> cifra y verifica el certificado del servidor (lo mas seguro)
#   MYSQL_SSL=1               -> cifra sin verificar el certificado (si no tienes el ca.pem)
if os.getenv("MYSQL_SSL_CA"):
    DB["ssl_ca"] = os.environ["MYSQL_SSL_CA"]
    DB["ssl_verify_cert"] = True
elif os.getenv("MYSQL_SSL", "").lower() in ("1", "true", "si", "yes"):
    DB["ssl"] = {"check_hostname": False}


def _conectar():
    conn = pymysql.connect(charset="utf8mb4", cursorclass=DictCursor, autocommit=False,
                           connect_timeout=5, **DB)
    with conn.cursor() as cur:
        cur.execute("SET NAMES utf8mb4 COLLATE utf8mb4_0900_ai_ci")
        cur.execute("SET SESSION group_concat_max_len = 1048576")
        cur.execute("SET time_zone = '+00:00'")          # los TIMESTAMP salen en UTC y el navegador los pasa a hora local
    conn.commit()
    return conn


class Pool:
    def __init__(self, maximo=10):
        self._libres = queue.LifoQueue()
        self._cupo = threading.BoundedSemaphore(maximo)
        self.closed = True

    def open(self):
        """Abre una conexión de prueba (falla si la base aún no acepta conexiones)."""
        self._libres.put(_conectar())
        self.closed = False

    @contextmanager
    def connection(self):
        self._cupo.acquire()
        conn = None
        try:
            try:
                conn = self._libres.get_nowait()
                conn.ping(reconnect=True)           # revive conexiones cerradas por el servidor
            except queue.Empty:
                conn = _conectar()
            try:
                yield conn
                conn.commit()
            except BaseException:
                try:
                    conn.rollback()
                except Exception:                   # noqa: BLE001  (conexión rota: se descarta)
                    conn.close()
                    conn = None
                raise
        finally:
            if conn is not None:
                self._libres.put(conn)
            self._cupo.release()


POOL = Pool()


def ejecutar(sql, params=None):
    """Ejecuta una consulta o un CALL y devuelve las filas como lista de diccionarios.

    Las columnas JSON (arreglos de arr(), arreglos de los procedimientos) llegan como listas de Python.
    """
    with POOL.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params or None)
            filas = list(cur.fetchall()) if cur.description else []
            if cur.description:
                for d in cur.description:
                    if d[1] == FIELD_TYPE.JSON:
                        for f in filas:
                            if isinstance(f[d[0]], (str, bytes)):
                                f[d[0]] = json.loads(f[d[0]])
            while cur.nextset():                    # un CALL deja un OK pendiente tras su SELECT
                pass
            return filas


def arr(expr, distinct=False, vacio=False):
    """Equivalente MySQL de array_agg(expr ORDER BY expr): un arreglo JSON ordenado.

    vacio=True devuelve [] (en vez de NULL) cuando no hay filas.
    """
    d = "DISTINCT " if distinct else ""
    sql = f"CAST(CONCAT('[', GROUP_CONCAT({d}JSON_QUOTE({expr}) ORDER BY {expr} SEPARATOR ','), ']') AS JSON)"
    return f"COALESCE({sql}, JSON_ARRAY())" if vacio else sql
