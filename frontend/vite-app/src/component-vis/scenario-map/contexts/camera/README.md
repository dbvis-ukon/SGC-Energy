# camera (dir)

Where the map camera is and where it should go.

## Files

| File                                                     | Content                                                                                                                                                                                                                                  |
|----------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`MapCameraContextManager.tsx`](./MapCameraContextManager.tsx) | `MapCameraProvider`. `useMapCameraContext` holds the next fly-to target and `flyTo`; `useMapViewportContext` gives the latest viewport, which the map updates on every move. The viewport is a snapshot for handlers and effects, not for rendering. |
| [`camera-helper.ts`](./camera-helper.ts)                 | Camera types, the start position (Stadelhofen), zoom limits per scope level, and `getNewBounds` to fit the camera to a geometry. The limits are soft: they bound what the user can reach without fighting a zoom across a level. |
