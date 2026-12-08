# map-vis (dir)

Everything drawn on the map. Each kind of data has a builder hook that turns the data contexts into a deck.gl layer;
`LayerProvider` collects them in drawing order. The builders use generic layer factories and keep geometry, styles and
interactions in separate files, so a hover or a scenario change only rebuilds what it affects.

Besides the deck.gl layers, the cluster badges are HTML elements placed over the map.

## Sub-directories

| Directory                                       | Content                                                                                   |
|-------------------------------------------------|-------------------------------------------------------------------------------------------|
| [`data-layer-builder/`](./data-layer-builder)   | One builder per data layer: base map, clusters, buildings and network                      |
| [`layer-factory/`](./layer-factory)             | Generic deck.gl layer factories used by the builders                                      |
| [`style-helper/`](./style-helper)               | Style types and helpers, a shader extension for the base map, and the loading overlay     |
| [`data-badge-builder/`](./data-badge-builder)   | HTML badges over each cluster showing its heating technology mix                          |

## Files

| File                                                 | Content                                                                                                                                         |
|------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------|
| [`LayerContextManager.tsx`](./LayerContextManager.tsx) | `LayerProvider` / `useLayerContext`: calls all builders and returns the layers bottom to top: base map, network edges and nodes, clusters, building polygons and extrusions, 3D model roofs and walls with their wireframes. |
| [`layer-context-helper.ts`](./layer-context-helper.ts) | The layer ids, also used as keys for hover state.                                                                                             |
