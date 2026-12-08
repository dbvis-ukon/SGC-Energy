# data_matching (dir)

Combines the parsed sources into clean plots and buildings. The 3D models are the base, since they are what the map
shows. Each model is matched to the ALKIS building data and the heat demand by ALKIS id (with the address as a
fallback), to the solar potential by location, and to the plot it stands on. Models missing crucial data, currently
mostly the heat demand, are skipped; the data sources are snapshots of different years, so some buildings are already
demolished or not built yet in one of them.

After matching, each building gets its volume and its surface areas per orientation. Walls touching a neighboring
building are not counted as outer walls.

## Sub-directories

| Directory                                 | Content                                                                    |
|-------------------------------------------|----------------------------------------------------------------------------|
| [`building_helper/`](./building_helper)   | Volume of the 3D models and the detection of shared walls                  |

## Files

| File                                                 | Content                                                                                                                                                              |
|------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`building_matching.py`](./building_matching.py)     | `create_plot_matched_data` / `load_plot_matched_data`: the matching described above. Each plot ends up with its main buildings and its auxiliary ones (garages, sheds). |
| [`building_matching_helper.py`](./building_matching_helper.py) | Cleaning ALKIS ids and addresses, the lookups by id and address, the solar roof index, and the surface area update.                                    |
| [`cleaned_building_types.py`](./cleaned_building_types.py) | `CleanPlotData` and `CleanBuildingData`, the output of this step, with their parts (address, volume, oriented surface areas).                                  |
