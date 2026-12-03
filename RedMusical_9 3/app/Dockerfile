# syntax=docker/dockerfile:1
# Contenedor de APLICACION de Red Musical (API REST + interfaz web, Flask)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=5001 \
    HOST=0.0.0.0

WORKDIR /app

# 1) Dependencias primero: esta capa se reutiliza mientras requirements.txt no cambie
COPY requirements.txt .
RUN pip install -r requirements.txt

# 2) Codigo de la aplicacion
COPY src/ .

# 3) No correr como root
RUN useradd --create-home --uid 1000 appuser && chown -R appuser /app
USER appuser

EXPOSE 5001

# Sano = el servidor responde Y llega a la base de datos
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import json,os,urllib.request as u; r=json.load(u.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/api/status', timeout=3)); raise SystemExit(0 if r.get('conectado') else 1)"

# La app es "sin estado" (sesion en cookie firmada, datos en MySQL). Para usar mas de
# un worker (WEB_CONCURRENCY) define SECRET_KEY: con ella todos los workers firman igual.
CMD ["sh", "-c", "exec gunicorn --workers ${WEB_CONCURRENCY:-1} --threads 8 --bind 0.0.0.0:${PORT} --access-logfile - app:app"]
