# photovoltaic_potential (dir)

Solar potential per roof surface from the Energieatlas BW, limited to roofs touching the quarter.

## Files

| File                                       | Content                                                                    |
|--------------------------------------------|----------------------------------------------------------------------------|
| [`pv_data_parser.py`](./pv_data_parser.py) | `parse_pv_potential` / `load_pv_potential`: reads the roof surfaces from the zip and filters them to the boundary. |
| [`pv_data_types.py`](./pv_data_types.py)   | `PvPotentialData`: geometry, ids and the potential values per roof surface. |
