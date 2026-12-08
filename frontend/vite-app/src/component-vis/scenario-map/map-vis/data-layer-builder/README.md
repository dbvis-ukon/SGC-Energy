# data-layer-builder (dir)

Builder hooks, one per kind of data. Each reads the data, scope, scenario and encoding contexts and returns a ready
deck.gl layer. The bigger ones are split into geometry (`*-builder` / `*-features`), styles and interactions.

What is visible depends on the scope level: in the cluster overview the clusters are the targets, inside a cluster its
buildings are, and the network shows the routes of the selected cluster.

## Sub-directories

| Directory                               | Content                                                              |
|-----------------------------------------|----------------------------------------------------------------------|
| [`cluster-layer/`](./cluster-layer)     | Clusters as merged building outlines                                 |
| [`building-layer/`](./building-layer)   | Building outlines, extrusions and the 3D models                      |
| [`network-layer/`](./network-layer)     | Power grid and heat network: nodes and edges along the streets       |

## Files

| File                                 | Content                                                                                                                                       |
|--------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------|
| [`BaseTileLayer.ts`](./BaseTileLayer.ts) | CARTO base map without labels, tinted per map theme through the tint extension. Uses CARTO tiles without an API key; add your own key or tile provider for a public deployment. |
