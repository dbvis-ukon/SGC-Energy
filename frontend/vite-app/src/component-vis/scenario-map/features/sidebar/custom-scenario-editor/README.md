# custom-scenario-editor (dir)

Editors for the custom scenario, shown in the sidebar while editing. Changes are only solved when the user calculates.

## Files

| File                                                     | Content                                                                                                                                                                                       |
|----------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`CustomScenarioEditor.tsx`](./CustomScenarioEditor.tsx) | Global settings: tech mix (or Optimal), retrofit bounds, and where the heat network may be fed in. Remembers the last fixed tech mix so turning Optimal off restores it instead of jumping to 50 %. |
| [`ClusterScenarioEditor.tsx`](./ClusterScenarioEditor.tsx) | The same per selected cluster. Without an override a cluster follows the global value; reset per cluster or for all.                                                                       |
