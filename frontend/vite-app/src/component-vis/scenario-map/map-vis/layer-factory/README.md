# layer-factory (dir)

Thin functions that create a configured deck.gl layer from data, styles and interactions. The builders use these
instead of creating layers directly, so render settings are in one place.

## Files

| File                                                                         | Content                                                                                                     |
|------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------|
| [`tile-layer.ts`](./tile-layer.ts)                                           | Raster tiles for the base map.                                                                              |
| [`polygon-layer.ts`](./polygon-layer.ts)                                     | Polygons, flat or extruded (clusters, buildings).                                                           |
| [`path-layer.ts`](./path-layer.ts)                                           | Lines on the ground (network edges), with depth testing off to avoid flickering against the buildings.     |
| [`point-layer.ts`](./point-layer.ts)                                         | Points (network nodes).                                                                                     |
| [`single-instance-simple-mesh-layer.ts`](./single-instance-simple-mesh-layer.ts) | One mesh drawn once, used for the 3D building models.                                                   |
| [`simple-mesh-layer.ts`](./simple-mesh-layer.ts)                             | A mesh repeated at many positions. **Unused:** not imported.                                                                |
