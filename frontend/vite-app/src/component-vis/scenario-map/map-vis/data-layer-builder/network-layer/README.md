# network-layer (dir)

The power grid and heat network of the selected scenario, drawn along the street network. Shown when the network
toggle is on, filtered by the chosen carrier.

## Files

| File                                                   | Content                                                                                                                         |
|--------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------|
| [`network-builder.ts`](./network-builder.ts)           | `useNetworkLayerBuilder`: node and edge features from the street network and scenario, and their point and path layers.        |
| [`network-style-nodes.ts`](./network-style-nodes.ts)   | Node styles: injection points stand out, house connections are muted; routes to the selected cluster are highlighted.          |
| [`network-style-edges.ts`](./network-style-edges.ts)   | Edge styles per carrier and scope.                                                                                              |
| [`network-interaction.ts`](./network-interaction.ts)   | Whether nodes and edges can be picked at the current scope.                                                                     |
