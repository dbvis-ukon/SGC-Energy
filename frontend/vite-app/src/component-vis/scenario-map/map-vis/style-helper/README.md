# style-helper (dir)

How map features get their colors and sizes. Every feature's style is resolved per interaction level, with the
precedence hover > selected > base; optional levels fall back to the base value. Resolvers never return `undefined`.

## Sub-directories

| Directory                                   | Content                                                                 |
|---------------------------------------------|-------------------------------------------------------------------------|
| [`layer-extensions/`](./layer-extensions)   | Custom deck.gl shader extensions                                        |
| [`loading-overlay/`](./loading-overlay)     | Overlay shown while the map or a scenario is loading                    |

## Files

| File                                             | Content                                                                                                     |
|--------------------------------------------------|-------------------------------------------------------------------------------------------------------------|
| [`map-style-types.ts`](./map-style-types.ts)     | Resolver, color and number map types, and the interaction levels.                                           |
| [`map-style-helper.ts`](./map-style-helper.ts)   | Default sizes per layer type and helpers to build static or map-based resolvers.                            |
| [`map-interaction-types.ts`](./map-interaction-types.ts) | `layerInteraction`: whether a layer is pickable and its click handler.                              |
