# contexts (dir)

All state of the scenario map, split by how often it changes. Data contexts change when a scenario is loaded or edited;
interaction contexts change with every hover or camera move and are kept small so they don't re-render the data side.

## Sub-directories

| Directory                       | Content                                                                                           |
|---------------------------------|---------------------------------------------------------------------------------------------------|
| [`data/`](./data)               | Scenario parameters, scenarios and everything derived from them                                   |
| [`interaction/`](./interaction) | Hover, pointer position, color encoding, display options and map theme                           |
| [`camera/`](./camera)           | Camera position, fly-to targets and zoom limits per scope level                                   |
