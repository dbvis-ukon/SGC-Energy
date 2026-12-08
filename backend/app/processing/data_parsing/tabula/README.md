# tabula (dir)

The TABULA building typology from the IWU calculator: typical building types per size and age class with their
envelope and energy values. A lookup table, not cut to the quarter.

## Files

| File                                           | Content                                                                                             |
|------------------------------------------------|-----------------------------------------------------------------------------------------------------|
| [`tabula_parser.py`](./tabula_parser.py)       | `parse_tabula` / `load_tabula`: reads the Excel sheet into records.                                  |
| [`tabula_key_mapping.py`](./tabula_key_mapping.py) | Which spreadsheet columns map to which fields.                                                   |
| [`tabula_types.py`](./tabula_types.py)         | `TabulaBuildingData`.                                                                               |
