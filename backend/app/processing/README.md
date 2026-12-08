# processing (dir)

Turns the raw data into the clean data of one quarter. `store/data_store.py` runs the steps in order; each step loads
its result from the cache if its inputs haven't changed, and computes and caches it otherwise.

Most steps follow the same pattern: a `parse_*` / `create_*` function does the work, and a `load_*` function wraps it
with the cache check. All geometry is processed in a metric projection (UTM 32N) and only converted to latitude and
longitude for transport.

## Sub-directories

| Directory                                                   | Content                                                                                  |
|-------------------------------------------------------------|------------------------------------------------------------------------------------------|
| [`store/`](./store)                                         | The data store that runs all steps for a quarter and holds their results                |
| [`data_parsing/`](./data_parsing)                           | One parser per raw data source                                                           |
| [`data_matching/`](./data_matching)                         | Combines plots, buildings, 3D models, heat demand and solar potential into clean buildings |
| [`data_graph_simplification/`](./data_graph_simplification) | Simplifies the OSM streets into a network and connects the houses to it                 |
| [`caching/`](./caching)                                     | Cache validation and the JSON format used to store results                               |
| [`geo_helper/`](./geo_helper)                               | Projections and conversion of geometry for transport                                     |
