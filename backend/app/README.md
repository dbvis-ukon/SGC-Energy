# app (dir)

The backend's Python package. The pipeline in `main.py` runs per quarter:

1. **Parse** every raw data source and cut it to the quarter (`processing/data_parsing/`).
2. **Match** plots, buildings, 3D models, heat demand and solar potential into clean buildings (`processing/data_matching/`).
3. **Simplify** the OSM streets into the network the energy grids can run along, and connect the houses
   (`processing/data_graph_simplification/`).
4. **Check** the results by writing them to the database and reading them back, without keeping them.
5. **Send** them to the optimization container, which processes them further and returns its results.
6. **Store** everything as one run of the quarter and write a new database seed.

Steps 1 to 3 are cached per step in `cache/`, so later runs only redo what changed.

## Sub-directories

| Directory                         | Content                                                                                |
|-----------------------------------|----------------------------------------------------------------------------------------|
| [`processing/`](./processing)     | Parsing, matching and simplification of the raw data, plus caching and geo helpers     |
| [`api/`](./api)                   | FastAPI routes (inbound) and the clients for database and optimization (outbound)      |
| [`data_models/`](./data_models)   | Shared types: graph base types and the payloads sent to the database and optimization |
| [`config/`](./config)             | Paths to the data and cache folders                                                    |
| [`lifecycle/`](./lifecycle)       | Start and shutdown hooks of the FastAPI app                                            |
| [`local_logging/`](./local_logging) | Colors for console output                                                            |

## Files

| File                   | Content                                                                                                                                                             |
|------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`main.py`](./main.py) | The pipeline, run with `python -m app.main`. The quarters to process are listed in `quarter_lookup` in `main()`; the pipeline version stored with each run is `PIPELINE_VERSION`. With `FULL_RERUN = False`, quarters already stored with that version are skipped, so only new or outdated quarters are computed. |
| [`asgi.py`](./asgi.py) | The FastAPI app started by the entrypoint. Only registers the routes and lifecycle; it does not run the pipeline.                                                  |
