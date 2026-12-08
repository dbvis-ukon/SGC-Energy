# scenario-viewer (dir)

Results of a solved scenario, in tabs for the whole quarter, the selected cluster and the selected building.

## Sub-directories

| Directory           | Content                                                         |
|---------------------|-----------------------------------------------------------------|
| [`input/`](./input) | The same views for the base state (today's quarter)             |

## Files

| File                                               | Content                                                                                                                                  |
|----------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------|
| [`OutputResultWrapper.tsx`](./OutputResultWrapper.tsx) | The tabs and the switch between the three views.                                                                                      |
| [`OutputQuarterView.tsx`](./OutputQuarterView.tsx) | Annual costs of the quarter split into energy costs, network expansion and households, injection into the networks, tech mix and retrofit level. |
| [`OutputClusterView.tsx`](./OutputClusterView.tsx) | The same for the selected cluster: costs, retrofit level, peak load and energy demand.                                                  |
| [`OutputBuildingView.tsx`](./OutputBuildingView.tsx) | The selected building: costs, retrofit level and measures, energy demand, and a link to the retrofit calculator. Household electricity uses the baseline without the heat pump's share. |
