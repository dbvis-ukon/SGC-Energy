# building-layer (dir)

Buildings in three forms: flat outlines, simple extrusions, and the LoD2 3D models (roofs and walls, each with a
wireframe). The 3D toggle switches between flat and 3D.

## Files

| File                                                   | Content                                                                                                                                                         |
|--------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`building-builder.ts`](./building-builder.ts)         | `useBuildingLayerBuilder`: all building layers, with style and interaction lookups that update with data, scope and hover.                                     |
| [`building-features.ts`](./building-features.ts)       | Turns buildings into polygon features. Merged buildings have no outline of their own, so their single buildings are used.                                       |
| [`building-styles.ts`](./building-styles.ts)           | Style lookups per layer and mode (normal, edit). They look repetitive on purpose so each layer can be adjusted on its own.                                      |
| [`building-interactions.ts`](./building-interactions.ts) | What a click does (enter a building, switch building, or pass the click to the cluster) and the camera move. Buildings can't be entered in edit mode or outside the selected cluster. |
