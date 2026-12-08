# backend (dir)

The backend parses the raw data, processes it per quarter and stores the result in the database. It is a data
pipeline, not a service for the frontend: the frontend gets everything from the optimization container. The FastAPI
app it runs only has test and health routes.

How to run the pipeline is described in `TECHNICAL_README.md` in the repository root.

## Sub-directories

| Directory                     | Content                                                                                      |
|-------------------------------|----------------------------------------------------------------------------------------------|
| [`app/`](./app)               | The Python package: pipeline, parsers, processing and the connections to database and optimization |
| [`mount-data/`](./mount-data) | Raw input data (not tracked, only the READMEs describing it)                                  |
| [`cache/`](./cache)           | Intermediate results of the parsers for faster local runs (not tracked)                       |

## Files

| File                                     | Content                                                                                                                                                         |
|------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`dev.Dockerfile`](./dev.Dockerfile)     | Local development image (`docker-compose.yml`): Python with the requirements. The whole `backend/` folder is mounted to `/usr/src`, so code, data and cache come from the host. |
| [`entrypoint.sh`](./entrypoint.sh)       | Starts the FastAPI app: uvicorn with hot reload when `DEV_MODE=true`, gunicorn otherwise.                                                                       |
| [`requirements.txt`](./requirements.txt) | Python dependencies.                                                                                                                                           |
| [`pyproject.toml`](./pyproject.toml)     | pytest and coverage settings.                                                                                                                                  |
| `.gitignore`                             | Keeps the raw data and cache out of git, except their READMEs.                                                                                                 |
