# frontend (dir)

The web interface: a React + TypeScript app built with Vite, served by the Vite dev server with hot reloading.

Only the optimization container is called by the frontend (`/api/opt`). The backend just parses and processes data
for the database and has no endpoints the frontend uses.

## Sub-directories

| Directory                 | Content                                              |
|---------------------------|------------------------------------------------------|
| [`vite-app/`](./vite-app) | The app itself: source code, config and dependencies |

## Files

| File                                 | Content                                                                                                                                                                                                           |
|--------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`dev.Dockerfile`](./dev.Dockerfile) | Local development image (`docker-compose.yml`). Only installs the dependencies; the source is mounted from the host and `node_modules` lives in its own Docker volume, so `yarn dev` picks up changes immediately. |
