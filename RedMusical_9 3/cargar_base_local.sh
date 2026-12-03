#!/bin/sh
set -e
cd "$(dirname "$0")"
set -a
. ./.env
set +a
docker run --rm -i --add-host=host.docker.internal:host-gateway -e MYSQL_PWD="$MYSQL_PASSWORD" mysql:8.0 \
  mysql --default-character-set=utf8mb4 -h "${MYSQL_HOST:-host.docker.internal}" -P "${MYSQL_PORT:-3306}" -u "$MYSQL_USER" < sql/cargar_todo.sql
echo "Base cargada en $MYSQL_DATABASE"
