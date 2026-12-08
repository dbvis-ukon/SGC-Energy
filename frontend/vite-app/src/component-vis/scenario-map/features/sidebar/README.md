# sidebar (dir)

The left panel of the scenario map. From top to bottom: scenario selection, then one of these views:

| View         | When                                                    | Shows                                             |
|--------------|---------------------------------------------------------|---------------------------------------------------|
| `editing`    | A custom scenario is being edited (wins over the rest)  | Global and per-cluster editor, *Calculate*        |
| `loading`    | The selected scenario is being solved                   | Loading state                                     |
| `error`      | Solving failed                                          | Error with status                                 |
| `noData`     | Nothing solved yet                                      | Placeholder                                       |
| `baseResult` | Base state selected                                     | Results of the current state                      |
| `result`     | A solved scenario                                       | Results of that scenario                          |

Results have three tabs (quarter, cluster, building) that follow the selection on the map. The gear button opens the
settings in a modal.

## Sub-directories

| Directory                                                 | Content                                                                    |
|-----------------------------------------------------------|----------------------------------------------------------------------------|
| [`scenario-selector/`](./scenario-selector)               | Scenario choice and the base state toggle                                  |
| [`scenario-viewer/`](./scenario-viewer)                   | Results of a solved scenario per quarter, cluster and building             |
| [`custom-scenario-editor/`](./custom-scenario-editor)     | Editors for the custom scenario, globally and per cluster                  |
| [`slider-components/`](./slider-components)              | The tech mix and retrofit sliders used by the editors                      |
| [`parameter-settings-menu/`](./parameter-settings-menu)   | Settings modal with the network parameters                                 |
| [`fallback-views/`](./fallback-views)                     | Loading, error and no-data states                                          |

## Files

| File                                                           | Content                                                                                                                       |
|----------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------|
| [`ScenarioMapSidebarWrapper.tsx`](./ScenarioMapSidebarWrapper.tsx) | The panel: collapse and settings buttons, selector, the current view and the settings modal. Jumps to the cluster tab when a cluster is selected on the map. |
| [`sidebar-view-helper.ts`](./sidebar-view-helper.ts)           | `SidebarView` and `SidebarResultScope`, and `useSidebarView`, which picks the view from scenario status and edit mode.       |
| [`sidebar-styles.css`](./sidebar-styles.css)                   | Styles of the panel.                                                                                                          |
