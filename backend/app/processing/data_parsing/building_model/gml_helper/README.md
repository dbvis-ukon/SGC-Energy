# gml_helper (dir)

Reading CityGML (LoD2) with lxml.

## Files

| File                                                       | Content                                                                                                                                                  |
|------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`gml_building_extraction.py`](./gml_building_extraction.py) | Parses a file's buildings and building parts, groups their surfaces by type, and builds the ground footprint as one 2D polygon (parts closer than a small tolerance are fused). |
| [`gml_surface_extraction.py`](./gml_surface_extraction.py) | Reads polygons and rings of each surface, including `xlink:href` references, and collects everything skipped with its reason in a report.               |
| [`gml_property_extraction.py`](./gml_property_extraction.py) | ALKIS id, creation date and address of a building, with a default for buildings without an address.                                                  |
| [`gml_types.py`](./gml_types.py)                           | CityGML namespaces and tag names, and which surface types form the building hull.                                                                        |
| [`gml_tree.py`](./gml_tree.py)                             | Debug helpers to print the element structure of a file.                                                                                                  |
