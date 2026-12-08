# building_model (dir)

The LoD2 3D building models. Reads the CityGML files straight from the zips, keeps the buildings inside the quarter,
and turns their surfaces (ground, roof, wall, closure) into planar surfaces and triangle meshes for the map and for
the surface area calculations. Coordinates are stored relative to a per-building origin, with the ground at height 0.

## Sub-directories

| Directory                                   | Content                                                               |
|---------------------------------------------|-----------------------------------------------------------------------|
| [`gml_helper/`](./gml_helper)               | Reading CityGML: buildings, surfaces and properties                   |
| [`geometry_helper/`](./geometry_helper)     | Vector math, planes, triangulation and mesh building                  |

## Files

| File                                                     | Content                                                                                                                       |
|----------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------|
| [`building_model_parser.py`](./building_model_parser.py) | `parse_3d_model_data` / `load_3d_model_data`: reads all tiles and processes the buildings matching the parsed plots.          |
| [`building_model_helper.py`](./building_model_helper.py) | Iterates the CityGML files inside the zips and converts raw buildings into surface buildings, keeping the source projection.   |
| [`building_model_types.py`](./building_model_types.py)   | The stages of a building: raw surfaces from the file, planar surfaces, triangle meshes, and the final `SurfaceBuilding`.       |
