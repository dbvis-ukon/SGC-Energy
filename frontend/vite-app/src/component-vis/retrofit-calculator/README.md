# retrofit-calculator (dir)

The retrofit calculator tab. The user picks a building (or a custom configuration), edits its data and the measures in
the sidebar, and the optimization container computes the result.

Data flow:

1. The available houses and measures come from the static data context; the default cost parameters are fetched once.
2. Choosing an address fills the sidebar with that building's data. Editing it switches to a custom configuration.
3. *Calculate* sends building, measures and cost parameters to the API and shows the returned solution.

Layout: `RetrofitWrapper` places the sidebar over the left edge of the tab and the result column in its own scroll
layer, so the sidebar stays in place while the page scrolls. The sidebar starts collapsed on narrow screens.

## Sub-directories

| Directory           | Content                                                              |
|---------------------|----------------------------------------------------------------------|
| [`chart/`](./chart) | Bar chart of costs or savings per measure                            |

## Files

| File                                                                         | Content                                                                                                                                                                                                                       |
|------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`RetrofitWrapper.tsx`](./RetrofitWrapper.tsx)                               | Entry point of the tab. Holds the selected house, measures, cost parameters and the current solution, requests the calculation, and renders sidebar and result.                                                              |
| [`RetrofitSidebar.tsx`](./RetrofitSidebar.tsx)                               | Collapsible side panel over the page. Collapsed it shrinks to a 48 px bar with only the toggle.                                                                                                                               |
| [`RetrofitSelector.tsx`](./RetrofitSelector.tsx)                             | Contents of the sidebar: address selection, building type and age class, dimensions, envelope (insulation thickness, placement, type), measures already done and planned, and the cost parameters with a reset.              |
| [`RetrofitSolutionViewer.tsx`](./RetrofitSolutionViewer.tsx)                 | The result column: overview, heat loss per element, measures ranked by cost efficiency and the heating estimate. Shows a hint before the first calculation and while loading.                                               |
| [`RetrofitSolutionOverview.tsx`](./RetrofitSolutionOverview.tsx)             | Current vs. target state: specific and total heat demand on the energy certificate scale, savings, investment and fixed costs, payback time. Includes the building profile.                                                  |
| [`RetrofitBuildingProfile.tsx`](./RetrofitBuildingProfile.tsx)               | Building portraits of current and target state side by side, with caption and legend. Renders the KPI tiles below.                                                                                                           |
| [`RetrofitSolutionHeatLoss.tsx`](./RetrofitSolutionHeatLoss.tsx)             | Transmission heat loss per envelope element and thermal bridges, current vs. target state, as hatched/solid bars with the reduction in percent and W/K. Scrolls horizontally on narrow screens.                             |
| [`RetrofitBuildingPortrait.tsx`](./RetrofitBuildingPortrait.tsx)             | SVG front view of the building, each element colored by its U-value. To scale from the 3D model where possible, schematic otherwise.                                                                                         |
| [`RetrofitSolutionRankedUpgradeViewer.tsx`](./RetrofitSolutionRankedUpgradeViewer.tsx) | Expandable list of the single measures in order of cost efficiency, each with new demand, savings and costs.                                                                                                       |
| [`RetrofitSolutionHeating.tsx`](./RetrofitSolutionHeating.tsx)               | Cost estimate for heat pump and district heating after the retrofit: installation, connection and annual energy costs, heating load.                                                                                         |
| [`RetrofitTooltip.tsx`](./RetrofitTooltip.tsx)                               | Shared tooltip of the charts (heating costs, building portrait). Takes a title and label/value rows and renders them in one style. The charts show it on mouse hover and on click/tap, so it also works on mobile. |
| [`retrofit.css`](./retrofit.css)                                             | Styles of the tab: the layout and scroll layers, sidebar, result sections.                                                                                                                                                   |
