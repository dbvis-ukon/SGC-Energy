# flex-layout-context (dir)

Everything about the layout model: which tabs exist, how the model is created, and how components open, rename and
switch tabs.

The model is created once and changed only through flexlayout actions. Tab contents are not re-rendered by layout
changes; a component that needs to react to its tab (size, visibility) uses the hooks from `layout-hooks.ts`.

```tsx
const {switchToTab} = useLayout();
switchToTab(LayoutTab.RetrofitCalculator);
```

## Files

| File                                                     | Content                                                                                                                                                                                                                                       |
|----------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`layout-tabs.ts`](./layout-tabs.ts)                     | `LayoutTab`: every tab type, used as its id and component name. `INITIAL_TABS`: the tabs open on start, in order, with their translated title. `Debug` exists but is not opened on start.                                                     |
| [`LayoutManagerContext.tsx`](./LayoutManagerContext.tsx) | `LayoutProvider`: creates the model, keeps the tab titles in sync with the language, and provides `addTabToActiveTabSet`, `changeName`, `changeTabComponent` and `switchToTab`. Needs the translation context above it.                    |
| [`layout-hooks.ts`](./layout-hooks.ts)                   | The context object and `useLayout`. For components inside a tab: `useTabNodeRect` (current size and position of the tab, updates on resize) and `useTabNodeValue` (any value read from the tab node, updates when the model changes).          |
| [`layout-manager-helper.ts`](./layout-manager-helper.ts) | Pure helpers: `buildInitialLayout` (the model JSON with global settings and `INITIAL_TABS`), `createNewNode`, `findTabNode` (by id, then by component) and `getActiveTabsetSafe` (the active tab set, or the first one).                      |
