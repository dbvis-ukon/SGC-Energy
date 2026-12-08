# heat_demand (dir)

The heat demand table of the Energieatlas BW. Not cut to the quarter; matched to the buildings later by ALKIS id.

## Files

| File                                               | Content                                                                         |
|----------------------------------------------------|---------------------------------------------------------------------------------|
| [`heat_demand_parser.py`](./heat_demand_parser.py) | `parse_heat_demand` / `load_heat_demand`: reads the CSV into records.           |
| [`heat_demand_helper.py`](./heat_demand_helper.py) | Maps the construction year to the IWU age class and estimates the floor count. |
| [`heat_demand_types.py`](./heat_demand_types.py)   | `HeatDemandData`, with the original German column names noted per field.        |
