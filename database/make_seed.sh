#!/usr/bin/env bash
# ---------------------------------------------------------------------
# Writes the data-only seed dump into the DB container's own /mount-data.
#
# Not called directly: the backend runs  SELECT create_seed_dump();
# which executes this script via COPY ... TO PROGRAM. It therefore runs
# as the postgres OS user inside the DB container, connects over the
# local socket, and its pg_dump always matches the server version.
#
# Atomic: dumps to a hidden temp file, verifies it, then renames it.
# The previous seed is kept as *.sql.old / *.dump.old (ignored by the restore).
# Log lines go to stderr, i.e. into the postgres server log.
# ---------------------------------------------------------------------
set -Eeuo pipefail

# create_seed_dump() pipes one row "<database>\t<user>" into stdin. Taken
# from there instead of POSTGRES_DB/POSTGRES_USER, which the program
# spawned by the server does not reliably see.
IFS=$'\t' read -r db user format || true
cat > /dev/null   # drain anything left
if [[ -z "${db:-}" || -z "${user:-}" || -z "${format:-}" ]]; then
    echo "[seed] ERROR: expected '<database>\t<user>\t<format>' on stdin - call SELECT create_seed_dump();" >&2
    exit 1
fi

case "$format" in
    plain)  ext=sql ;;
    custom) ext=dump ;;
    *) echo "[seed] ERROR: unknown format '${format}'" >&2; exit 1 ;;
esac

SEED_DIR="${SEED_DIR:-/mount-data}"

schema_version="$(psql -v ON_ERROR_STOP=1 -Atq --username "$user" --dbname "$db" \
    -c "SELECT value FROM schema_meta WHERE key = 'schema_version'")"

base="${SEED_DIR}/seed_schema_v${schema_version}"
target="${base}.${ext}"
tmp="$(mktemp "${SEED_DIR}/.seed_schema_v${schema_version}.XXXXXX")"
trap 'rm -f "$tmp"' EXIT

pg_dump --username "$user" --dbname "$db" \
    --format="$format" --data-only --exclude-table-data=schema_meta \
    --no-owner --no-privileges \
    --file "$tmp"

# The archive must be complete/readable before it replaces the old one
if [[ "$format" == custom ]]; then
    pg_restore --list "$tmp" > /dev/null
else
    grep -q -- '-- PostgreSQL database dump complete' "$tmp"
fi
chmod 644 "$tmp"   # mktemp creates 0600; allow reading/copying it out

for old in "${base}.sql" "${base}.dump"; do
    if [[ -f "$old" ]]; then
        mv -f "$old" "${old}.old"
    fi
done
mv -f "$tmp" "$target"

echo "[seed] wrote ${target} ($(stat -c %s "$target") bytes)" >&2

