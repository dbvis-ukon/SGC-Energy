#!/usr/bin/env bash
# ---------------------------------------------------------------------
# Restores the data-only seed dump matching the current schema version.
#
# Runs only on a fresh data directory (the postgres entrypoint skips
# /docker-entrypoint-initdb.d otherwise), right after 01_schema.sql.
#
#   no seed for this schema version -> start with an empty schema
#   seed present but broken         -> fail loudly, DB stays empty
#                                      (single transaction)
#
# Must be executable: the entrypoint *sources* non-executable .sh files,
# and an 'exit' would then terminate the entrypoint itself.
# ---------------------------------------------------------------------
set -Eeuo pipefail

SEED_DIR="${SEED_DIR:-/mount-data}"

schema_version="$(psql -v ON_ERROR_STOP=1 -Atq \
    --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
    -c "SELECT value FROM schema_meta WHERE key = 'schema_version'")"

base="${SEED_DIR}/seed_schema_v${schema_version}"

if [[ -f "${base}.sql" && -f "${base}.dump" ]]; then
    echo "[seed] ERROR: both ${base}.sql and ${base}.dump exist - remove one." >&2
    exit 1
elif [[ -f "${base}.sql" ]]; then
    seed="${base}.sql"
elif [[ -f "${base}.dump" ]]; then
    seed="${base}.dump"
else
    echo "[seed] No seed at ${base}.{sql,dump} - starting with empty schema v${schema_version}."
    shopt -s nullglob
    others=("${SEED_DIR}"/seed_schema_v*.sql "${SEED_DIR}"/seed_schema_v*.dump)
    if (( ${#others[@]} > 0 )); then
        echo "[seed] WARNING: found seeds for other schema versions, ignored:"
        printf '[seed]   %s\n' "${others[@]}"
    fi
    exit 0
fi


echo "[seed] Restoring ${seed} into schema v${schema_version} ..."

if [[ "$seed" == *.sql ]]; then
    psql \
        -v ON_ERROR_STOP=1 \
        --quiet \
        --single-transaction \
        --username "$POSTGRES_USER" \
        --dbname "$POSTGRES_DB" \
        --file "$seed" > /dev/null
else
    pg_restore \
        --username "$POSTGRES_USER" \
        --dbname "$POSTGRES_DB" \
        --data-only \
        --single-transaction \
        --exit-on-error \
        --no-owner \
        --no-privileges \
        "$seed"
fi


echo "[seed] Restore complete:"


