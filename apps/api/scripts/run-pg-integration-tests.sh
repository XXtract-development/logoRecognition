#!/usr/bin/env bash
#
# Story 13.7 — integratietestrunner van de API, met Postgres en MySQL.
#
# Start twee wegwerpcontainers op 127.0.0.1, elk op een door Docker toegewezen poort:
#   - Postgres (pgvector): past de vliegwiel-migraties toe (`prisma migrate deploy`);
#   - MySQL 8.0 met TLS uit, voor de inlogtest (de client moet dan de publieke
#     sleutel van de server ophalen).
# Daarna draaien de vitest-integratietests (vitest.integration.config.ts). Beide
# containers worden altijd op naam verwijderd, ook bij een fout.
#
# Wachtwoorden worden per run gegenereerd en nergens getoond of gecommit.
# Draait NOOIT tegen ACC/productie.
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${API_DIR}"

IMAGE="pgvector/pgvector:pg16"
CONTAINER_NAME="logoreco-itest-pg-$$"
PG_PASSWORD="postgres"

MYSQL_IMAGE="mysql:8.0.46"
MYSQL_CONTAINER_NAME="logoreco-itest-mysql-$$"
random_hex() { od -An -tx1 -N16 /dev/urandom | tr -d ' \n'; }
MYSQL_ROOT_PASSWORD="$(random_hex)"
MYSQL_APP_PASSWORD="$(random_hex)"
MYSQL_APP_USER="signin"
MYSQL_DATABASE="signin_throwaway"

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: docker niet gevonden — Postgres-integratietest (AC3) vereist een echte engine." >&2
  exit 2
fi

cleanup() {
  docker rm -f -v "${CONTAINER_NAME}" >/dev/null 2>&1 || true
  docker rm -f -v "${MYSQL_CONTAINER_NAME}" >/dev/null 2>&1 || true
}
trap cleanup EXIT

echo "==> Start wegwerp-Postgres (${IMAGE}) container ${CONTAINER_NAME}"
docker run -d --rm \
  --name "${CONTAINER_NAME}" \
  -e POSTGRES_PASSWORD="${PG_PASSWORD}" \
  -e POSTGRES_DB=postgres \
  -p 0:5432 \
  "${IMAGE}" >/dev/null

# MySQL meteen mee starten: de initialisatie loopt dan gelijk op met Postgres.
echo "==> Wegwerp-MySQL (${MYSQL_IMAGE}, zonder TLS) container ${MYSQL_CONTAINER_NAME}"
docker run -d --rm \
  --name "${MYSQL_CONTAINER_NAME}" \
  -e MYSQL_ROOT_PASSWORD="${MYSQL_ROOT_PASSWORD}" \
  -e MYSQL_DATABASE="${MYSQL_DATABASE}" \
  -e MYSQL_USER="${MYSQL_APP_USER}" \
  -e MYSQL_PASSWORD="${MYSQL_APP_PASSWORD}" \
  -p 127.0.0.1:0:3306 \
  "${MYSQL_IMAGE}" --tls-version='' >/dev/null

MYSQL_PORT="$(docker port "${MYSQL_CONTAINER_NAME}" 3306/tcp | head -1 | sed 's/.*://')"
if [ -z "${MYSQL_PORT}" ]; then
  echo "ERROR: kon toegewezen MySQL-poort niet bepalen." >&2
  exit 1
fi

# Lees de door Docker toegewezen host-poort terug (vermijdt free-port-races).
HOST_PORT="$(docker port "${CONTAINER_NAME}" 5432/tcp | head -1 | sed 's/.*://')"
if [ -z "${HOST_PORT}" ]; then
  echo "ERROR: kon toegewezen Postgres-poort niet bepalen." >&2
  exit 1
fi
echo "==> Postgres op host-poort ${HOST_PORT}"

export DATABASE_URL="postgresql://postgres:${PG_PASSWORD}@localhost:${HOST_PORT}/postgres?schema=public"
# Env die de import-keten (core/db, ml-client) verwacht.
export NODE_ENV="test"
export ML_SERVICE_URL="${ML_SERVICE_URL:-http://localhost:8001}"

echo "==> Wacht tot Postgres accepteert"
# Via TCP peilen: de tijdelijke init-server luistert alleen op de socket en herstart nog.
for i in $(seq 1 60); do
  if docker exec "${CONTAINER_NAME}" pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1; then
    break
  fi
  sleep 1
  if [ "${i}" -eq 60 ]; then
    echo "ERROR: Postgres kwam niet online binnen 60s." >&2
    exit 1
  fi
done

echo "==> Applicatierol aanmaken (migraties 0007/0008 GRANT'en aan 'logorecognition')"
docker exec "${CONTAINER_NAME}" psql -U postgres -d postgres -v ON_ERROR_STOP=1 -c \
  "DO \$\$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'logorecognition') THEN CREATE ROLE logorecognition; END IF; END \$\$;"

echo "==> Prisma-client genereren + migraties toepassen"
npx prisma generate >/dev/null
npx prisma migrate deploy

# Alleen root peilt, via TCP. Zonder --get-server-public-key faalt de probe altijd.
echo "==> Wacht tot MySQL via TCP accepteert (root, max 90s)"
MYSQL_DEADLINE=$((SECONDS + 90))
until docker exec -e MYSQL_PWD="${MYSQL_ROOT_PASSWORD}" "${MYSQL_CONTAINER_NAME}" \
  mysql --get-server-public-key -h127.0.0.1 -uroot -e 'SELECT 1' >/dev/null 2>&1; do
  if [ "${SECONDS}" -ge "${MYSQL_DEADLINE}" ]; then
    echo "ERROR: MySQL kwam niet online binnen 90s." >&2
    exit 1
  fi
  sleep 1
done
# Ook de gepubliceerde host-poort moet verbinding aannemen.
until (exec 3<>"/dev/tcp/127.0.0.1/${MYSQL_PORT}") 2>/dev/null; do
  if [ "${SECONDS}" -ge "${MYSQL_DEADLINE}" ]; then
    echo "ERROR: MySQL-poort op de host niet bereikbaar binnen 90s." >&2
    exit 1
  fi
  sleep 1
done

# Het inlogcheck-bestand gebruikt de applicatierol; root alleen voor seeding en FLUSH.
export AUTH_DATABASE_URL="mysql://${MYSQL_APP_USER}:${MYSQL_APP_PASSWORD}@127.0.0.1:${MYSQL_PORT}/${MYSQL_DATABASE}"
export AUTH_TEST_ADMIN_URL="mysql://root:${MYSQL_ROOT_PASSWORD}@127.0.0.1:${MYSQL_PORT}/${MYSQL_DATABASE}"

echo "==> Integratietests draaien"
npx vitest run --config vitest.integration.config.ts

echo "==> Klaar"
