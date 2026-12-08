# derived (dir)

Data computed from the building data and the selected scenario, so layers and UI don't each compute it themselves.
Stacked in this order, each one using the ones above:

1. **Mapping**: which buildings and merged buildings belong to which cluster, and the other way round.
2. **Info content**: the values shown per cluster and building in the sidebar, badges and pop-ups.
3. **Colors and numbers**: a color and a number (e.g. height) per map feature for the current encoding.

## Files

| File                                                                           | Content                                                                                                                                                       |
|--------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`DataMappingContextManager.tsx`](./DataMappingContextManager.tsx)             | `DataMappingProvider`: cluster mappings, built from the optimal solution so cluster ids stay stable while the user switches scenarios or edits.               |
| [`data-mapping-helper.ts`](./data-mapping-helper.ts)                           | The mapping types and the functions that build them; unmatched ids are skipped.                                                                              |
| [`DataInfoContentContextManager.tsx`](./DataInfoContentContextManager.tsx)     | `DataInfoContentProvider`: prepared content per cluster and building for the selected scenario.                                                              |
| [`data-info-content-helper.ts`](./data-info-content-helper.ts)                 | Content types and `simplifyTechnologyShare`, which rounds the heat pump / district heating share for display.                                               |
| [`DataColorAndNumberMapContextManager.tsx`](./DataColorAndNumberMapContextManager.tsx) | `DataColorAndNumberMapProvider`: color and number maps per id for the layers, depending on scenario and color encoding.                              |
| [`derived-context-template.tsx`](./derived-context-template.tsx)               | Template for a new derived context (keyed data, stable empty value). **Unused:** template only.                                                                               |
