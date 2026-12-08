# scenario-map (dir)

The scenario map tab: a deck.gl map of the quarter with the energy supply scenarios, a sidebar to choose and edit
scenarios, and floating map controls.

The tab is built from two layers of providers:

1. **Data** (`ScenarioMapWrapper`): scenario parameters → scenarios (input and solved outputs) → derived data
   (cluster mappings, sidebar content, colors and numbers per feature).
2. **Interaction** (`ScenarioMapLayout`): map theme → color encoding and display options → hover → pointer position →
   camera → deck.gl layers.

Everything below reads from these contexts, so the map, badges and sidebar always show the same state. The quarter,
cluster and building the user has zoomed into come from the global semantic scope.

## Sub-directories

| Directory                         | Content                                                                                      |
|-----------------------------------|----------------------------------------------------------------------------------------------|
| [`contexts/`](./contexts)         | State of the map: data, derived data, camera and interaction                                 |
| [`map-vis/`](./map-vis)           | Everything drawn on the map: deck.gl layers, styles and the HTML badges over the clusters    |
| [`features/`](./features)         | UI around the map: sidebar, map controls, legend and pop-ups                                 |
| [`base-map-vis/`](./base-map-vis) | The deck.gl map component and shared geometry types                                          |

## Files

| File                                             | Content                                                                                                                                                                      |
|--------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`ScenarioMapWrapper.tsx`](./ScenarioMapWrapper.tsx) | Entry point of the tab: stacks the data providers.                                                                                                                        |
| [`ScenarioMapLayout.tsx`](./ScenarioMapLayout.tsx)   | Stacks the interaction providers and places the parts: sidebar (450 px, collapsible to 48 px), loading overlay, map with badges, control stack, legend and attribution. |
