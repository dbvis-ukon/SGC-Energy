# geometry_helper (dir)

Geometry for the 3D building surfaces, written without a geometry library for 3D.

## Files

| File                                             | Content                                                                                                                                         |
|--------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------|
| [`model_geometry_helper.py`](./model_geometry_helper.py) | Vector math, a building's origin (footprint centroid, lowest point), surface normals (Newell), planes, areas and bounding boxes.         |
| [`planar_surfaces.py`](./planar_surfaces.py)     | Turns raw surfaces into planar surfaces relative to the building's origin: maps surface types, classifies closures, and flips walls that face inward. |
| [`triangulation.py`](./triangulation.py)         | Triangulates planar surfaces (earcut in the surface's own plane) and combines them into one mesh per building.                                  |
