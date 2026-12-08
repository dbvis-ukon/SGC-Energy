# cluster-layer (dir)

Clusters have no geometry of their own; they are drawn from the outlines of their merged buildings, without borders,
so they appear as one area.

## Files

| File                                             | Content                                                                                                                       |
|--------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------|
| [`cluster-builder.ts`](./cluster-builder.ts)     | `useClusterLayerBuilder`: geometry and the polygon layer.                                                                     |
| [`cluster-styles.ts`](./cluster-styles.ts)       | Fill and line per cluster depending on scope level, hover, selection and edit mode.                                          |
| [`cluster-interactions.ts`](./cluster-interactions.ts) | What a click does (enter a cluster, or switch to another one at the same zoom) and the camera move to the cluster.      |
