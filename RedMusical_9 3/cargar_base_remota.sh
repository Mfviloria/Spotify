set -e
[ -f .env ] || { echo "Falta .env (cp .env.remoto.example .env)"; exit 1; }
set -a; . ./.env; set +a
for f in 01_schema 02_functions 03_procedures 04_views 05_triggers 06_seed; do
  echo ">> $f.sql"
  docker run --rm -i -v "$PWD/sql:/sql:ro" -e MYSQL_PWD="$MYSQL_PASSWORD" mysql:8.0 \
    mysql --default-character-set=utf8mb4 --ssl-mode=REQUIRED \
    -h "$MYSQL_HOST" -P "${MYSQL_PORT:-3306}" -u "$MYSQL_USER" "$MYSQL_DATABASE" < "sql/$f.sql"
done
echo "Listo: base compartida creada."
