# semantic-scope (dir)

Tracks how far the user has zoomed into the data. The scope is stored as a trail of ids, and its length is the level:

| Level             | Trail                                   | Status                                       |
|-------------------|-----------------------------------------|----------------------------------------------|
| `QuarterOverview` | `[]`                                    | Start level, a quarter is picked and entered |
| `ClusterOverview` | `[quarterId]`                           | Quarter ids are the DB `quarter_id`s         |
| `SingleCluster`   | `[quarterId, clusterId]`                |                                              |
| `SingleBuilding`  | `[quarterId, clusterId, buildingId]`    |                                              |

Components switch on `scope.level`, and the quarter-based data providers reload when the `quarterId` changes.

## Files

| File                                                                     | Content                                                                                                                                                                                                                       |
|--------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`scope-levels.ts`](./scope-levels.ts)                                   | `ScopeLevel` and the typed `Scope`. `LEVELS_BY_DEPTH` is the only place the order of levels is defined; a new level is added there. Also pure helpers: read ids from a scope, find the parent level, and tell whether a change zooms in or out. |
| [`SemanticScopeContextManager.tsx`](./SemanticScopeContextManager.tsx)   | `SemanticScopeProvider`. Split into two contexts so components that only change the scope don't re-render on every change: `useScopeState` (the current scope) and `useScopeActions` (`drillTo`, `scopeOut`, `reset`). |
