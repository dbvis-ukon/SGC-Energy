# Demonstrator for Smart Green City Energy

## District Energy Planning

This website is being developed as part of the [Smart Green City project Energieplanung im Quartier](https://smart-green-city-konstanz.de/Energieplanung). The development is led by the Numerical Optimization and Data Analysis & Visualization research groups at the University of Konstanz, in collaboration with Stadtwerke Konstanz and the City of Konstanz. The project is funded through the Model Projects Smart Cities programme of the Federal Ministry for Housing, Urban Development and Building.

This demonstrator is still in a early prototype phase and will be updated in the future, there are no guarantees to correctness or final working pipelines at this stage.

## Documentation Navigation

- [Frontend](frontend)
- [Backend](backend)
- [Opt](opt)

## Data Availability

This release does not yet include a working dataset or a complete data-loading pipeline. All three services
(frontend, backend, opt) will build and start successfully, but the backend and opt containers currently start
with no data loaded, and the frontend will display placeholder content.

This is expected behavior as some of the data required to run a full
end-to-end demonstration comes from internal institutional sources that cannot be published alongside this
repository. Where possible, references to publicly available data sources are kept in file and variable names
to make it easier to assemble a compatible dataset yourself.

A minimal working example with a runnable dataset is planned for a future release.



## Starting the Project

### Docker Compose Overview

This project uses [Docker Compose](https://docs.docker.com/compose/) to provide a fully self-contained runtime
environment. Docker Compose automatically builds and starts all required services, including:

- the **frontend** (React application),
- the **backend** (Python + FastAPI service),
- and the **optimization** (Also Python + FastAPI service),

with the correct configuration and networking between components.

Using Docker Compose ensures that the demonstrator runs in a consistent and reproducible environment without requiring
manual installation of Python, Node.js, or other dependencies.

### Prerequisites

Before starting the project, install Docker Desktop from the official website:

- https://www.docker.com/products/docker-desktop/

Docker Desktop includes both the Docker engine and Docker Compose.

After installation, ensure Docker is running. You can verify this by opening a terminal and executing:

```bash
docker --version
docker compose version
```

### Starting the Demonstrator

The entire project can be brought up using:

```bash
docker compose up --build
```

This will build the frontend, backend and the optimization container and start all services with local networking from the
`docker-compose.yml`.

### Accessing the application

Once successfully built and started the services are available at:

* Frontend: [`localhost:3000`](http://localhost:3000).
* Backend API Docs: [`localhost:3000/api`](http://localhost:3000/api)

## Stopping the Demonstrator

In the terminal which ran the build command, press `Ctrl/Cmd + C` or consult Docker Desktops UI.

To remove containers and free resources, run:

```bash
docker compose down
```

(Side Note: this will not fully remove all images and volumes, check the official Docker Documentation for help with
that)

## Third-party dependencies

This project uses third-party open source libraries, including but not limited to:

- React (MIT License)
- D3 (BSD License)
- deck.gl (MIT License)
- FastAPI (MIT License)
- numpy, pandas (BSD License)
- SciPy (BSD License)
- SCIP (Apache 2.0 License) 


All third-party libraries remain under their respective licenses.
Dependencies are installed via package managers and are not redistributed in this repository.

## Tested Environment

The Demonstrator was last tested with:

Docker Engine Version: 29.0.1  
Docker Compose Version: v2.40.3-desktop.1  
Docker Desktop Version: 4.79.0

Frontend Docker image: node:25-bookworm-slim  
Backend Docker image: python:3.12.7-slim-bookworm  
Opt Docker image: python:3.12.7-bookworm

OS Name: Microsoft Windows 11  
OS Version: 25H2 (OS Build 26200.7840)