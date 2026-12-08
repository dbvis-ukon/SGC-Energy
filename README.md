# Demonstrator for Smart Green City Energy

## District Energy Planning

This website is being developed as part of the
[Smart Green City project Energieplanung im Quartier](https://smart-green-city-konstanz.de/Energieplanung).
The development is led by the Numerical Optimization and Data Analysis & Visualization research groups at the
University of Konstanz, in collaboration with Stadtwerke Konstanz and the City of Konstanz. The project is funded
through the Model Projects Smart Cities programme of the Federal Ministry for Housing, Urban Development and Building.

The scenario editor shows how different energy supply concepts (heat pumps, heating networks, individual solutions)
and building retrofit levels affect an urban district. The scenarios are shown on an interactive map, and an
optimization model computes them.

This demonstrator is still an early prototype and will be updated. At this stage, there is no guarantee that results
are correct or that the data pipelines are complete.

## Documentation

- [User README](USER_README.md): how to use the tool
- [Technical README](TECHNICAL_README.md): how the tool is set up and how the database is filled
- [Raw data README](backend/mount-data/raw_data/README.md): which data sources are expected and how the files are named
- Services: [Frontend](frontend), [Backend](backend), [Optimization](opt), [Database](database)

Every folder also has its own README describing its sub-folders and files.

## Data Availability

This repository contains no data, but all required input data is openly available:

1. Download the datasets listed in the [raw data README](backend/mount-data/raw_data/README.md) and store each file
   in its subfolder there.
2. Start the services (see below). Without data, the database starts with empty tables and the frontend displays
   placeholder content.
3. Run the backend pipeline. It processes the raw data, fills the database and writes a seed dump that is loaded
   automatically on every later start. The steps are described in the
   [Technical README](TECHNICAL_README.md#filling-the-database).

## Starting the Project

### Docker Compose Overview

This project uses [Docker Compose](https://docs.docker.com/compose/) to provide a self-contained runtime environment.
Docker Compose builds and starts all required services:

- the **frontend** (React + Vite application),
- the **backend** (Python + FastAPI service),
- the **optimization** (Python + FastAPI service, using Pyomo and the SCIP solver),
- the **database** (PostgreSQL),

with the configuration and networking between them already set up.

With Docker Compose, the demonstrator runs in a consistent, reproducible environment, and you do not need to install
Python, Node.js, PostgreSQL or a solver yourself.

### Prerequisites

Install Docker Desktop from the official website:

- https://www.docker.com/products/docker-desktop/

Docker Desktop includes both the Docker Engine and Docker Compose.

After installation, make sure Docker is running. You can check this in a terminal with:

```bash
docker --version
docker compose version
```

### Starting the Demonstrator

Start the whole project from the repository root with:

```bash
docker compose up --build
```

This builds the frontend, backend, optimization and database images and starts all services as defined in
`docker-compose.yml`.

The first build takes noticeably longer than later ones, because the optimization image compiles the SCIP solver from
source. Later builds reuse the cached layers.

The source folders are mounted into the containers, so changes to the code reload automatically during development.

### Accessing the Application

Once the services are built and running, they are available at:

- Frontend: [`localhost:3000`](http://localhost:3000)
- Backend API docs: [`localhost:3000/api/backend`](http://localhost:3000/api/backend)
- Optimization API docs: [`localhost:3000/api/opt`](http://localhost:3000/api/opt)

The backend (port `5001`), optimization (port `6000`) and database (port `5432`) are also published directly on
`localhost` for development.

### Before Running It Publicly

The Docker Compose setup is meant for local use only:

- The database credentials in `docker-compose.yml` are local development defaults. Change them before exposing any
  service.
- The imprint and privacy policy pages contain placeholders. Fill in your own details before running the application
  publicly.
- No production deployment configuration is included. The `/health` routes of the backend and optimization services
  can be used as liveness checks for a deployment you build on top.

## Stopping the Demonstrator

In the terminal running the build command, press `Ctrl/Cmd + C`, or stop the containers in the Docker Desktop UI.

To remove the containers and free resources, run:

```bash
docker compose down
```

This does not remove the built images or the `node_modules` volume. See the official Docker documentation on how to
remove those. The database keeps no data between starts: every start begins with empty tables, or with a seed dump
if one is present in `database/mount-data/`.

## Third-Party Dependencies

This project uses third-party open source software, including but not limited to:

- React, Ant Design, Tailwind CSS, Vite (MIT License)
- deck.gl, luma.gl, loaders.gl (MIT License)
- D3 (ISC License)
- FastAPI, Pydantic (MIT License)
- NumPy, pandas, SciPy, GeoPandas, Shapely (BSD License)
- Pyomo (BSD License)
- SCIP, PySCIPOpt (Apache 2.0 License)
- PostgreSQL (PostgreSQL License)

All third-party software remains under its respective license. Dependencies are installed by package managers or
downloaded during the Docker build, and are not redistributed in this repository.

## Tested Environment

The demonstrator was last tested with:

Docker Engine version: 29.9.3  
Docker Compose version: v5.7.1  
Docker Desktop version: 4.100.1

Frontend Docker image: node:25-bookworm-slim  
Backend Docker image: python:3.12.7-slim-bookworm  
Optimization Docker image: python:3.12.7-bookworm  
Database Docker image: postgres:18-trixie

OS name: Microsoft Windows 11 Pro  
OS version: 26H2 (OS Build 26300.9974)

## License

This project is licensed under the [MIT License](LICENSE).
