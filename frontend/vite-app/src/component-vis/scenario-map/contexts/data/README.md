# data (dir)

The scenario data, from what the user sets to what the map draws. The providers are stacked in this order:

1. **Parameters**: what the user chose (tech mix, retrofit level, network parameters).
2. **Scenarios**: the base state and the solved scenarios for these parameters.
3. **Derived**: mappings between clusters and buildings, content for sidebar and badges, and colors and numbers per
   map feature.

## Sub-directories

| Directory                                   | Content                                                                    |
|---------------------------------------------|----------------------------------------------------------------------------|
| [`parameter-context/`](./parameter-context) | User input and network parameters for the scenarios                        |
| [`scenario-context/`](./scenario-context)   | Loads the base state and solves and caches the scenarios                   |
| [`derived/`](./derived)                     | Everything computed from building data and scenarios for display           |
| [`demo/`](./demo)                           | Test geometry. **Unused**                                                   |
