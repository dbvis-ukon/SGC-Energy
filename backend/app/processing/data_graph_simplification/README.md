# data_graph_simplification (dir)

Turns the OSM street graph into a simpler network the power grid and heat network can be routed along:

1. **Simplify**: remove streets that aren't needed and replace complex junctions and roundabouts
   (cycles in the graph) by a few center lines.
2. **Connect houses**: add a node per house and connect it to the nearest street.
3. **Prune**: remove dead ends that don't lead to a house.

## Sub-directories

| Directory                                       | Content                                                                         |
|-------------------------------------------------|---------------------------------------------------------------------------------|
| [`simplification/`](./simplification)           | The simplification of streets and junction areas                               |
| [`house_connections/`](./house_connections)     | Connecting houses to the street network                                         |
| [`graph_helper/`](./graph_helper)               | Shared graph operations, cycle detection and debug drawing                     |
| [`smoothing/`](./smoothing)                     | Smoothing of street lines. **Unused:** call commented out                                  |

## Files

| File                                             | Content                                                                                                                                       |
|--------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------|
| [`simple_streets.py`](./simple_streets.py)       | `create_simplified_street_network_data` / `load_simplified_street_network_data`: runs the three steps. Its cache depends on the inputs, not on raw files. |
| [`simple_street_types.py`](./simple_street_types.py) | `StreetNode`, `StreetEdge`, `HouseNode`, the cycle and cluster types used during simplification, and `IdAllocator` for new ids.        |
