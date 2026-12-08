# flex-layout (dir)

The tab layout, built on [flexlayout-react](https://github.com/caplin/FlexLayout). Dragging, closing, renaming and
maximizing tabs are turned off in `buildInitialLayout`, so the layout stays fixed for users. Each tab has a type from `LayoutTab`, and the widget factory decides which component it shows.

To add a new tab type: add it to `LayoutTab` in `flex-layout-context/layout-tabs.ts`, then add its case to the
`switch` in `WidgetFactory.tsx`. The `switch` is exhaustive, so a missing case fails to compile. If the tab should be
open on start, also add it to `INITIAL_TABS`.

## Sub-directories

| Directory                                       | Content                                                                             |
|-------------------------------------------------|-------------------------------------------------------------------------------------|
| [`flex-layout-context/`](./flex-layout-context) | Tab types, the layout model and context, and hooks for components inside a tab      |
| [`example-components/`](./example-components)   | Debug tab for testing the layout and the API                                        |

## Files

| File                                     | Content                                                                                                                                                         |
|------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`MainLayout.tsx`](./MainLayout.tsx)     | Renders the flexlayout `Layout` with the model and factory from the context. It fills its nearest positioned parent (the `Content` area in `App.tsx`).          |
| [`WidgetFactory.tsx`](./WidgetFactory.tsx) | Maps each `LayoutTab` to its component. Pages and the retrofit calculator are wrapped in `PageBackground`; the scenario map fills the whole tab.              |
