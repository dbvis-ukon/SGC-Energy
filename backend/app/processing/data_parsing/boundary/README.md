# boundary (dir)

The polygon of the quarter everything else is cut to. A quarter is given as a name plus a list of district idents
(`STV` in the districts file). With idents, their districts are merged into one polygon; without idents, a hand-drawn
boundary is used (e.g. `Stadelhofen_Custom` in `main.py`).

## Files

| File                                       | Content                                                                                                         |
|--------------------------------------------|-----------------------------------------------------------------------------------------------------------------|
| [`boundary_parser.py`](./boundary_parser.py) | `parse_boundary_data` / `load_boundary_data`: reads the districts and builds the quarter's boundary. Fails if an ident doesn't exist. |
| [`boundary_helper.py`](./boundary_helper.py) | Projection of the polygons, the district lookup by ident, and the hand-drawn boundary's coordinates.          |
| [`boundary_types.py`](./boundary_types.py)   | `BaseBoundaryType` (name and idents, as used in `main.py`), `QuarterData` and `BoundaryData`.                 |
