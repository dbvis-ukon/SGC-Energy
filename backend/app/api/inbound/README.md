# inbound (dir)

The FastAPI routes of the backend. The frontend doesn't use them; they remain for testing the container.

## Files

| File                                 | Content                                                                    |
|--------------------------------------|----------------------------------------------------------------------------|
| [`core_router.py`](./core_router.py) | `build_router`: combines the routers below into the one used in `asgi.py`. |
| [`demo_routes.py`](./demo_routes.py) | `/random-number`, a connection test.                                       |
| [`k8s_routes.py`](./k8s_routes.py)   | `/health`.                                                                 |
| [`data_routes.py`](./data_routes.py) | Old data route. **Unused:** fully commented out.                                     |
