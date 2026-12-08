# database (dir)

The database consists of a simple Docker container running a PostgreSQL instance. On first initialization it creates
the schema and restores the matching seed dump from `mount-data/` (see below).

## Sub-directories

| Directory                    | Content                                                                         |
|------------------------------|---------------------------------------------------------------------------------|
| [`mount-data/`](./mount-data) | Seed dumps the database is restored from on startup (not tracked, only the README) |

## Files

| File                                   | Content                                                                                                                                                                                                                         |
|----------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`schema.sql`](./schema.sql)           | The complete table layout. Runs first on an empty database (copied in as `01_schema.sql`). Also defines `schema_version` (in `schema_meta`) and the `create_seed_dump()` function the backend calls to write a new seed.         |
| [`restore_seed.sh`](./restore_seed.sh) | Runs right after the schema (as `02_restore_seed.sh`). Loads `mount-data/seed_schema_v<N>.dump` or `.sql` for the current schema version in one transaction. Without a matching seed the database starts with empty tables.   |
| [`make_seed.sh`](./make_seed.sh)       | Writes a new seed dump into `mount-data/`. Never called by hand: `create_seed_dump()` starts it inside the container. Keeps the previous seed as `*.old`.                                                                      |
| [`dev.Dockerfile`](./dev.Dockerfile)   | Image for local development (`docker-compose.yml`): PostgreSQL 18 plus the three files above.                                                                                                                                   |
| `.gitignore`                           | Keeps everything in `mount-data/` out of git except its README.                                                                                                                                                                 |

## How the data gets in

The database holds no data of its own. Everything comes from a seed dump:

1. **Startup:** the Postgres entrypoint runs `schema.sql` and then `restore_seed.sh`, but only on an empty data directory.
   Locally the data directory is a `tmpfs`, so every `docker-compose up` starts empty and restores the seed again.
2. **Filling the database:** the backend parses and processes the raw data and stores each quarter as one
   `pipeline_run` (a single transaction, checked by reading it back). The entity tables (`plots`, `buildings`,
   `street_network`, `grid_network`, `tabula`, `optimization`) store the processed objects as `jsonb`, keyed by that
   run. `active_run` marks which run is served per quarter.
3. **New seed:** after the commit the backend calls `SELECT create_seed_dump();`, which writes
   `mount-data/seed_schema_v<N>.dump` (or `.sql` with `SEED_FORMAT=plain` in the backend). Locally this folder is
   mounted from the host, so the new seed is immediately on disk and used on the next start.

Whenever `schema.sql` changes, bump `schema_version`. Seeds carry the version in their file name, so an old dump is
never loaded into a new schema; it is skipped with a warning and the tables stay empty until the backend writes a new
seed.
