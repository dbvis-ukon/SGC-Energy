# api-handler (dir)

All calls to the API and the types of their responses. Requests use axios with a relative base path (`/api/opt`), which
the Vite dev server forwards to the optimization container. The frontend gets all its data from there; the
backend is not called.

## Files

| File                                                           | Content                                                                                                                                                                                                            |
|----------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`optimization-data-requests.ts`](./optimization-data-requests.ts) | All data requests: plots and buildings, building lookup, street network, network parameters, pipe catalog (DN), the base scenario and scenario solutions, and the retrofit houses, cost parameters and results. |
| [`optimization-data-types.ts`](./optimization-data-types.ts)   | Request and response types for the retrofit calculator and the scenarios (network input and output, costs, clusters, buildings, edges). Comments like `// CleanBuildingOutput` name the matching Python type.    |
| [`backend-data-types.ts`](./backend-data-types.ts)             | Types of the processed plots and buildings (geometry, addresses, surfaces, volumes). Produced by the backend pipeline, but served through the optimization container.                                              |
| [`base-data-requests.ts`](./base-data-requests.ts)             | Shared helpers: `getBasePath` for the API prefix and `getErrorMessage` for readable errors. Also test requests (random number) used by the debug tab.                                                             |
| [`backend-data-requests.ts`](./backend-data-requests.ts)       | **Unused:** empty, the frontend makes no requests to the backend.                                                                                                                                                                |
