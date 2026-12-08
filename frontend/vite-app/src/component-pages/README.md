# component-pages (dir)

Simple content pages, each shown in its own tab. They are placed on `PageBackground` in the widget factory, which
draws the illustrations next to the centered page.

## Sub-directories

| Directory                                   | Content                                                 |
|---------------------------------------------|---------------------------------------------------------|
| [`LandingPage/`](./LandingPage)             | Home page: project description, links to both tools, data sources |
| [`SourcesPage/`](./SourcesPage)             | Literature used for both tools, grouped by category     |
| [`ImprintPage/`](./ImprintPage)             | Imprint with partner logos                              |
| [`PrivacyPolicyPage/`](./PrivacyPolicyPage) | Privacy policy                                          |

## Files

| File                                         | Content                                                                                                                                                                                                                                                                                       |
|----------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`PageBackground.tsx`](./PageBackground.tsx) | Wraps a tab's content and draws `bg-left.svg` / `bg-right.svg` in the space next to the centered page, anchored to the bottom of the tab. The tab size comes from `useTabNodeRect`, so the images follow every resize. The content gets its own scroll layer on top. Props set the page width, the minimum tab width for the images, offsets and the background color; `debug` shows the measured sizes, which are also written as `data-*` attributes on the root element for checking in the browser. |
