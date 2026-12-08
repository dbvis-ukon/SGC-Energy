# data_parsing (dir)

One parser per raw data source. Each reads its folder in `mount-data/raw_data/`, converts the data into typed
records, cuts it to the quarter's boundary where that makes sense, and caches the result.

Every parser folder has the same layout: `*_parser.py` with `parse_*` (the work) and `load_*` (cache check around
it), `*_helper.py` for the details, and `*_types.py` for the records it produces. Running a parser file directly
parses only that source, with debug plots.

## Sub-directories

| Directory                                             | Source                                     | Cut to quarter |
|-------------------------------------------------------|--------------------------------------------|----------------|
| [`boundary/`](./boundary)                             | City districts, or a hand-drawn boundary   | Defines it     |
| [`plots/`](./plots)                                   | ALKIS plots, buildings and land use        | Yes            |
| [`building_model/`](./building_model)                 | LoD2 3D building models (CityGML)          | Yes            |
| [`heat_demand/`](./heat_demand)                       | Heat demand per building                   | No, by ALKIS id |
| [`photovoltaic_potential/`](./photovoltaic_potential) | Solar potential per roof surface           | Yes            |
| [`tabula/`](./tabula)                                 | TABULA building typology                   | No, a table    |
| [`osm/`](./osm)                                       | OpenStreetMap streets                      | Yes            |
| [`grid/`](./grid)                                     | **Leftover:** scheduled for removal        | –              |
