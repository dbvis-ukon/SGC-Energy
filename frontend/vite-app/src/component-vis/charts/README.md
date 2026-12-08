# charts (dir)

Generic chart components drawn with plain SVG instead of a chart library. They only draw; colors and values come from
the caller. Mostly used in the scenario map sidebar.

## Files

| File                               | Content                                                                                                                                       |
|------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------|
| [`DonutChart.tsx`](./DonutChart.tsx) | Ring chart with any number of segments. Hover shows a tooltip, a click selects a segment (thicker ring, label above the center value) until clicked again. |
| [`MarkerBar.tsx`](./MarkerBar.tsx) | Read-only bar with a single marker, like a slider without a handle. Shows a computed value, e.g. the retrofit level of an optimized result.    |
