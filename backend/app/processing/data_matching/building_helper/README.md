# building_helper (dir)

Calculations on the 3D model of a single building.

## Sub-directories

| Directory                                               | Content                                                               |
|---------------------------------------------------------|-----------------------------------------------------------------------|
| [`model_3d_wall_proximity/`](./model_3d_wall_proximity) | Finds which parts of a wall are covered by a neighboring building     |

## Files

| File                                                             | Content                                                                                        |
|------------------------------------------------------------------|------------------------------------------------------------------------------------------------|
| [`model_3d_abstraction_helper.py`](./model_3d_abstraction_helper.py) | Volume of a building from its 3D model; flat or degenerate shapes get no volume.           |
