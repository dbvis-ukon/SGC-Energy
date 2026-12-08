# model_3d_wall_proximity (dir)

Detects walls that touch a neighboring building, so they don't count as outer walls losing heat. Buildings are first
found by footprint distance, then each wall is checked against the neighbors' walls in 3D.

## Files

| File                                             | Content                                                                                                                                              |
|--------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`footprint_proximity.py`](./footprint_proximity.py) | `ProximityIndex`: collects all building footprints and finds candidates close to each building. Includes a debug plot.                          |
| [`wall_proximity.py`](./wall_proximity.py)       | For one wall: clips the neighbors' surfaces to a thin slab in front of it and returns how much of the wall is blocked and by which neighbors.       |
