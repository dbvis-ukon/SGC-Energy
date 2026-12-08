# interaction (dir)

State that changes with what the user does on the map. Hover and pointer position change on every mouse move, so they
are built to re-render as little as possible.

## Sub-directories

| Directory                               | Content                                                              |
|-----------------------------------------|----------------------------------------------------------------------|
| [`encoding-context/`](./encoding-context) | Color encoding and display options chosen in the map controls      |
| [`theme-context/`](./theme-context)     | Map theme, picked automatically from scenario and edit mode          |

## Files

| File                                                     | Content                                                                                                                                                                                                  |
|----------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`HoverContext.tsx`](./HoverContext.tsx)                 | `HoverProvider`: the hovered feature per layer. Several layers can be set at once, and `useHoveredIdOnLayer` lets a layer subscribe to its own entry only.                                             |
| [`PointerPositionContext.tsx`](./PointerPositionContext.tsx) | `PointerPositionProvider`: the pointer position over the map, fed by the map and read through subscriptions instead of state, so moving the mouse doesn't re-render. `useFollowPointer` moves an element along. |
| [`interaction-types.ts`](./interaction-types.ts)         | Types for hover entries, click and hover handlers, and tooltip content.                                                                                                                                 |
