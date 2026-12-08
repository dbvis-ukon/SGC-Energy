# osm (dir)

Streets from the OpenStreetMap export, as a graph of nodes and edges cut to the quarter. The raw input for the street
simplification.

## Files

| File                                       | Content                                                                                                                         |
|--------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------|
| [`osm_parser.py`](./osm_parser.py)         | `parse_osm_data` / `load_osm_data`: reads the OSM XML and builds the street graph.                                              |
| [`osm_parser_helper.py`](./osm_parser_helper.py) | Keeps only ways with a wanted `highway` type, projects and rounds the coordinates, filters to the boundary and checks the streets. |
| [`osm_graph_types.py`](./osm_graph_types.py) | `OSMNode` and `OSMEdge`.                                                                                                    |
