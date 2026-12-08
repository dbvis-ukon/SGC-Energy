# theme-context (dir)

The overall look of the map. Not chosen by the user: it follows the scenario and the edit mode.

## Files

| File                                                         | Content                                                                                                         |
|--------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------|
| [`MapThemeContextManager.tsx`](./MapThemeContextManager.tsx) | `MapThemeProvider`: `blueprint` while a custom scenario is edited, `input` for the base state, `scenario` otherwise. |
| [`map-theme-helper.ts`](./map-theme-helper.ts)               | `MapThemeType`.                                                                                                 |
