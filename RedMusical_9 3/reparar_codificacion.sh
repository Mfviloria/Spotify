#!/bin/sh
set -e
M='mysql --default-character-set=utf8mb4 -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"'
for f in reparar_codificacion 02_functions 03_procedures 05_triggers reparar_codificacion_datos; do
  echo ">> $f"
  docker compose exec -T db sh -c "$M" < "sql/$f.sql"
done
echo "Listo: tildes corregidas."
