# plots (dir)

Plots, buildings and land use from the ALKIS shapefiles, cut to the quarter.

## Files

| File                                         | Content                                                                                                                       |
|----------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------|
| [`plot_parser.py`](./plot_parser.py)         | `parse_plots` / `load_plots`: extracts the needed shapefiles from the zip, filters them to the boundary and wanted building types. |
| [`plot_parser_helper.py`](./plot_parser_helper.py) | Data checks, handling of duplicate plots, splitting multi-polygons, and the filter that links buildings, plots and land use. |
| [`plot_types.py`](./plot_types.py)           | `PlotData`, `BuildingData` and `DistrictAreaUse`.                                                                             |
