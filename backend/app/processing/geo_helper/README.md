# geo_helper (dir)

Coordinate systems and conversions.

## Files

| File                                                     | Content                                                                                                                                       |
|----------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------|
| [`geo_projections_config.py`](./geo_projections_config.py) | The projections: `LOCALIZED_CRS` (UTM 32N, meters, used for all processing), `ETRS89_CRS` (the LoD2 data's projection) and `WGS84_CRS` (latitude and longitude, for the frontend). Re-exported by `__init__.py`. |
| [`geometry_helper.py`](./geometry_helper.py)             | Transformers between projections and functions that convert plots, buildings and nodes into the WGS84 transport format.                       |
