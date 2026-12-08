# input (dir)

Results of the base state, shown when *Show base state* is on. Same tab structure as the scenario results.

## Files

| File                                               | Content                                                                                               |
|----------------------------------------------------|-------------------------------------------------------------------------------------------------------|
| [`InputResultWrapper.tsx`](./InputResultWrapper.tsx) | The tabs and the switch between the three views.                                                    |
| [`InputQuarterView.tsx`](./InputQuarterView.tsx)   | Energy demand and loads of the quarter, grid connections, retrofit potential and possible savings.   |
| [`InputClusterView.tsx`](./InputClusterView.tsx)   | The same for the selected cluster.                                                                   |
| [`InputBuildingView.tsx`](./InputBuildingView.tsx) | The selected building, with a link to open it in the retrofit calculator.                            |
