# chart (dir)

Bar chart of the retrofit result: investment costs or energy savings per measure, in the order of the ranked measures.
Drawn with plain SVG.

## Files

| File                                                   | Content                                                                                                                                                                                  |
|--------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`RetrofitChartWrapper.tsx`](./RetrofitChartWrapper.tsx) | Turns the solution into chart rows and holds the toggle between costs and savings.                                                                                                       |
| [`SingleBarChart.tsx`](./SingleBarChart.tsx)           | One horizontal bar per measure (single value), plus a curve left of the bars: cumulative costs, or the remaining energy demand after each measure. Exports the row height and gap.       |
