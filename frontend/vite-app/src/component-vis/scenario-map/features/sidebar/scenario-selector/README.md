# scenario-selector (dir)

The scenario choice at the top of the sidebar.

## Files

| File                                                 | Content                                                                                                                                                 |
|------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`ScenarioSelector.tsx`](./ScenarioSelector.tsx)     | Choice between Optimal, Heat pump, District heating and Custom, and the toggle to show the base state.                                                  |
| [`use-scenario-selector.ts`](./use-scenario-selector.ts) | `useScenarioSelectorUpdater`: selects a scenario and handles edit mode, e.g. opens the editor right away when Custom has nothing solved for the current parameters. |
| [`scenario-selector.css`](./scenario-selector.css)   | Styles of the selector.                                                                                                                                 |
