# data_models (dir)

Types shared across the pipeline. Types of a single parsing or processing step live next to that step.

## Files

| File                                         | Content                                                                                                                                                               |
|----------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`base_data_types.py`](./base_data_types.py) | `BaseNode` and `BaseEdge`, the common shape of all graph nodes and edges (OSM, streets).                                                                        |
| [`transport_types.py`](./transport_types.py) | The payloads that leave the backend: plots and buildings in WGS84 for transport, the street network payload, and the optimization's response.               |
