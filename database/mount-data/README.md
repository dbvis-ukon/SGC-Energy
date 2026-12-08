# mount-data (dir)

Seed dumps for the database. Mounted into the container as `/mount-data`.
Nothing here is tracked by git except this README.

## Files

| File                          | Content                                                                                                         |
|-------------------------------|-----------------------------------------------------------------------------------------------------------------|
| `seed_schema_v<N>.dump`       | Data-only dump (compressed binary) for schema version `N`. Restored on every fresh start.                       |
| `seed_schema_v<N>.sql`        | Same as plain SQL, readable for debugging (backend with `SEED_FORMAT=plain`). Only one of the two may exist.   |
| `seed_schema_v<N>.dump.old`   | The previous seed, kept when a new one is written. Ignored on restore.                                          |

`N` has to match `schema_version` in `schema.sql`. Seeds for other versions are ignored, and the database then starts
with empty tables.

To get data, either copy a matching seed into this folder, or let the backend run its processing pipeline, which writes
a new seed here once it has stored the results.
