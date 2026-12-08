# data-badge-builder (dir)

HTML badges placed over the map at each cluster's center, showing its heating technology mix. They are positioned by
transforms written directly on every camera move, so moving the map doesn't re-render React.

Only cluster badges exist for now; building badges overlapped too much on narrow footprints.

## Sub-directories

| Directory                                       | Content                                         |
|-------------------------------------------------|-------------------------------------------------|
| [`content-components/`](./content-components)   | What is inside a badge                          |
| [`icons/`](./icons)                             | The icons in a badge and their scaling          |

## Files

| File                                   | Content                                                                                                                         |
|----------------------------------------|---------------------------------------------------------------------------------------------------------------------------------|
| [`BadgeOverlay.tsx`](./BadgeOverlay.tsx) | Renders one slot per anchor and updates their screen positions with the camera.                                               |
| [`BadgeSlot.tsx`](./BadgeSlot.tsx)     | Position and pointer handling of one badge; hidden badges don't catch hover or clicks.                                          |
| [`badge-anchors.ts`](./badge-anchors.ts) | `useBadgeAnchors`: one anchor per cluster centroid, depending on the selected cluster and edit mode.                          |
| [`badge-helper.ts`](./badge-helper.ts) | `BadgeKind`, `BadgeAnchor` and key helpers.                                                                                    |
