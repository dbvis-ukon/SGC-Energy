# database (dir)

Everything the pipeline does with the database. The connection settings come from the `POSTGRES_*` environment
variables set in `docker-compose.yml`.

## Files

| File                                     | Content                                                                                                                                                                                                                                     |
|------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`db_connection.py`](./db_connection.py) | One shared connection, reconnected when it is missing or dead.                                                                                                                                                                              |
| [`db_queries.py`](./db_queries.py)       | Inserts per entity type, reads to get the data back, and `store_quarter_data`: replaces a quarter's previous run in one transaction and then calls `create_seed_dump()` (format from `SEED_FORMAT`, `custom` by default). Insert functions refuse to run outside a transaction. |
| [`db_test.py`](./db_test.py)             | Round-trip checks: write the backend data or the optimization results, read them back and compare, inside a transaction that is always rolled back.                                                                                         |
| [`db_validate.py`](./db_validate.py)     | `assert_same` and `diff`: compares what was sent with what came back and lists every difference with its path; raises `RoundTripError`.                                                                                                     |
