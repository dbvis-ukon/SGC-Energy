# base-map-vis (dir)

The map itself, independent of what is drawn on it.

## Files

| File                                           | Content                                                                                                                                                                                                                             |
|------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`BaseDeckGLMap.tsx`](./BaseDeckGLMap.tsx)     | The deck.gl component. Takes its layers from the layer context and its view from the camera context, keeps the view inside the allowed bounds (but not during a fly-to), feeds the pointer position, and reports the first rendered frame as loaded. Children (the badges) are rendered on top. |
| [`map-feature-types.ts`](./map-feature-types.ts) | Geometry types for the layers (points, paths, polygons) and mesh attribute types for the 3D building models, in a shape luma.gl accepts.                                                                                          |
