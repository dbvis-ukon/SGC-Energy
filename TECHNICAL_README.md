# Technical README

How the demonstrator is put together, how to run it locally and how the database gets its data. Each folder has its
own README with details about its files.

## Containers

| Container      | Folder                    | Local port | Role                                                                                                         |
|----------------|---------------------------|------------|--------------------------------------------------------------------------------------------------------------|
| `frontend`     | [`frontend/`](./frontend) | 3000       | React app. Talks only to the optimization container (`/api/opt`).                                           |
| `optimization` | `opt/`                    | 6000       | FastAPI app that serves all data to the frontend and runs the scenario and retrofit optimizations.           |
| `backend`      | [`backend/`](./backend)   | 5001       | Parses and processes the raw data and writes the results to the database. Not used by the frontend.          |
| `database`     | [`database/`](./database) | 5432       | PostgreSQL. Holds the processed data per quarter and is restored from a seed dump on every start.            |

```
raw data ──► backend ──► optimization (/process_data) ──► backend ──► database ──► seed dump
                                                                         │
frontend ◄──────────────── optimization (loads its data on startup) ◄────┘
```

## Prerequisites

- Docker with Docker Compose
- [Git LFS](https://git-lfs.com/): the raw data archives, CSV and JSON files are stored with LFS. Without it you only
  get pointer files.

## Running locally

```bash
docker-compose up --build
```

Then open [localhost:3000](http://localhost:3000).

Frontend, backend and optimization run in development mode: their source folders are mounted from the host, so changes
reload automatically.

The database keeps nothing between starts. On every start it restores the seed dump from `database/mount-data/` that
matches the current schema version. With a matching seed the app has data right away; without one the tables are empty
and the database has to be filled first (see below).

## Filling the database

1. **Get the raw data.** All sources, export settings and expected file names are listed in
   [`backend/mount-data/raw_data/README.md`](./backend/mount-data/raw_data/README.md). Each file goes into its subfolder
   there.
2. **Start everything** with `docker-compose up --build`.
3. **Run the backend pipeline** inside the running backend container:

   ```bash
   docker exec -it sgc-energy-backend python -m app.main
   ```

   > **TODO:** make starting the pipeline more user-friendly. It can also run outside the container, since Docker
   > exposes the database and optimization ports on `localhost`, but that needs the matching environment variables.

   The quarters to process are listed in `quarter_lookup` in `backend/app/main.py`. For each quarter the pipeline:
    - parses and processes the raw data (plots, buildings, streets, TABULA data),
    - writes it to the database and reads it back to check it,
    - sends it to the optimization container for further processing and waits for the result,
    - stores everything as one run of that quarter and writes a new seed dump to `database/mount-data/`.
4. **Restart the optimization container** so it loads the new data:

   ```bash
   docker-compose restart optimization
   ```

   The optimization container reads its data from the database only once at startup. If it starts before the quarter
   it serves exists, it logs that no run was found and starts without data.

The new seed is used automatically on the next start, so the pipeline only has to run again when the raw data or the
processing changes.

Whenever `database/schema.sql` changes, bump its `schema_version`. Seeds are named after this version, so an old seed is
skipped and the pipeline has to run once to write a new one.

## Local caches

`backend/cache/` and `opt/cache/` hold intermediate results as JSON to speed up local development. The data the app
serves always comes from the database.
