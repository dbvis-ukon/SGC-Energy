# global-data-handler (dir)

Contexts that load data once and share it with every tab. Each provider fetches its data, stores it together with the
key it was loaded for, and exposes a `pending` / `ready` / `error` status, so components can wait for the data.

| Provider                   | Loads                                                                        | Reloads when             |
|----------------------------|------------------------------------------------------------------------------|--------------------------|
| `StaticDataProvider`       | Network parameters, pipe catalog, retrofit houses and measures               | Never (once on startup)  |
| `BuildingDataProvider`     | Plots, buildings and the merged building lookup                              | The quarter changes      |
| `GraphNetworkDataProvider` | Street network and the lookups from buildings and providers to street nodes | The quarter changes      |

The quarter comes from the semantic scope, which sits above both quarter-based providers.

## Sub-directories

| Directory                               | Content                                                                          |
|-----------------------------------------|----------------------------------------------------------------------------------|
| [`semantic-scope/`](./semantic-scope)   | The current zoom level (quarter → cluster → building) and the ids selected so far |

## Files

| File                                                               | Content                                                                                                                                                                                       |
|--------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`StaticDataContextManager.tsx`](./StaticDataContextManager.tsx)   | `StaticDataProvider` / `useStaticDataContext`: data that doesn't depend on the quarter.                                                                                                        |
| [`BuildingDataContext.tsx`](./BuildingDataContext.tsx)             | `BuildingDataProvider` / `useBuildingDataContext`: plots and buildings of the current quarter, indexed by id.                                                                                 |
| [`GraphNetworkContextManager.tsx`](./GraphNetworkContextManager.tsx) | `GraphNetworkDataProvider` / `useGraphNetworkDataContext`: street nodes and edges indexed by id, plus which street segments the network edges and house connections run along. The rest of the file is old, commented-out layer code. |
| [`data-helper.ts`](./data-helper.ts)                               | Shared helpers: the `DataStatus` values, `KeyedData` (data plus the key it belongs to), `resolveStatus` and `currentData` to avoid showing data of a previous quarter, and `makeIndexable` to turn a list into a lookup by id. |
