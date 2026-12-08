# loading-overlay (dir)

Overlay over the map while the map, its base data or a scenario is loading.

## Files

| File                                           | Content                                                                                                                                              |
|------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`MapLoadingOverlay.tsx`](./MapLoadingOverlay.tsx) | The overlay with its message; keeps the last message while fading out.                                                                         |
| [`map-loading-helper.ts`](./map-loading-helper.ts) | `useMapLoadingState`: combines map, data and scenario loading into one state. Cases like edit mode or a failed solve count as not loading, so the overlay never stays forever. |
| [`Loading.css`](./Loading.css)                 | Styles of the overlay.                                                                                                                               |
