# api (dir)

Communication with the outside: routes this app offers, and clients for the services it calls.

## Sub-directories

| Directory                   | Content                                                                 |
|-----------------------------|-------------------------------------------------------------------------|
| [`outbound/`](./outbound)   | Database access and the HTTP client for the optimization container      |
| [`inbound/`](./inbound)     | The FastAPI routes: only test and health routes                         |
