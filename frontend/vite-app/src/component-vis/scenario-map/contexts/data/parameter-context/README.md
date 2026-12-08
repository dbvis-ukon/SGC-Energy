# parameter-context (dir)

Everything the user can set for the scenarios. Each time the parameters are applied, their version goes up; solved
scenarios are cached per version, so changed parameters lead to a new solve while switching back and forth between
scenarios doesn't.

User input holds cluster ids and is therefore only valid for the quarter it was made in.

## Files

| File                                                             | Content                                                                                                                                                                                                                                                                                              |
|------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`ScenarioParameterContext.tsx`](./ScenarioParameterContext.tsx) | `ParameterSelectorProvider`. State: user input (tech mix and retrofit bounds, globally or per cluster, and which injection points may feed the heat network), network parameters with their defaults, the pipe catalog and the custom editing mode. Actions to change and reset each of them, `applyParameters`, and `getScenarioRequestParameters` to build a solve request. Use the narrow `useScenarioParameterState` / `useScenarioParameterActions` hooks where possible. |
| [`scenario-parameter-helper.ts`](./scenario-parameter-helper.ts) | Defaults and key types. The tech mix starts undefined ("Optimal", the solver picks it freely); the retrofit bounds start at real values because their slider has no optimal mode.                                                                                                                  |
