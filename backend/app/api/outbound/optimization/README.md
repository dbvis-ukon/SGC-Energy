# optimization (dir)

Calls to the optimization container. Its URL comes from `OPTIMIZATION_API_URL`; outside a container the client falls
back to a local address.

## Files

| File                                                 | Content                                                                                                                                                                                        |
|------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`client.py`](./client.py)                           | Shared `httpx` client with timeouts, and helpers for single, parallel and job requests. Long work runs as a job: post to `<path>/jobs`, then poll `<path>/jobs/<id>` every few seconds and log its progress until it is done. |
| [`procesing_requests.py`](./procesing_requests.py)   | `get_processed_optimization_data`: sends the processed quarter (plots, buildings, street network, TABULA data) to `/process_data` and returns the optimization's results.               |
| [`demo_requests.py`](./demo_requests.py)             | `test_optimization_connection`: checks the container is reachable before the long request; stops the pipeline with a clear message if not.                                                     |
