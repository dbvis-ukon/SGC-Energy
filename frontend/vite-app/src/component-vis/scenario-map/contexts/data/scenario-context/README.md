# scenario-context (dir)

Loads the base state (the "input" scenario) of the current quarter and solves the selected scenario through the API.
Results are stored per quarter and per `option@parameterVersion`, so each combination is solved only once. A custom
scenario is not solved while it is being edited, only when the user calculates it.

## Files

| File                                                             | Content                                                                                                                                                                                                                                       |
|------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`ScenarioContextManager.tsx`](./ScenarioContextManager.tsx)     | `ScenarioProvider`. `useScenarioState`: status per option, the selected option, the selected result (`unifiedScenario`, input or output), and the optimal solution as `baseClusterScenario`, which defines the clusters. `useScenarioActions`: select an option and calculate the custom scenario. |
| [`scenario-types.ts`](./scenario-types.ts)                       | `ScenarioOption` (`input`, `optimal`, `dh`, `hp`, `custom`), `ScenarioStatus`, their translation keys, the default option and the store type.                                                                                                 |
| [`scenario-helper.ts`](./scenario-helper.ts)                     | Empty store and initial statuses.                                                                                                                                                                                                             |
