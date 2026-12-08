# store (dir)

Runs the processing steps for one quarter and keeps their results in memory for `main.py`.

## Files

| File                                 | Content                                                                                                                                                                                                                                                                 |
|--------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`data_store.py`](./data_store.py)   | `DataStore` and `get_data_store` (a single shared instance). `load_all(quarter)` runs, in order: boundary, plots, 3D models, heat demand, solar potential, TABULA, matching into clean plots and buildings, OSM streets and street simplification. Can also be run on its own for development. |
