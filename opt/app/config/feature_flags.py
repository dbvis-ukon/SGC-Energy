import os

# Deployment feature flags, read once at startup.

# SCENARIO_LOCK=true: only the precomputed scenarios (optimal, hp, dh, mixed) are served and custom scenario
# solves are refused, so the public deployment never starts expensive SCIP solves.
# k8s: k8s/opt/helm.yaml defaults to "true", the CI deploy settings set "false" for every branch except main.
# Local docker-compose sets "false"; unset (e.g. running opt directly) also means unlocked.
# The frontend's nginx gets the same flag and then forwards only the API routes the frontend uses
# (no docs, no /process_data), see frontend/nginx-deployment/nginx.template.conf.
SCENARIO_LOCK: bool = os.environ.get("SCENARIO_LOCK", "false").strip().lower() in ("1", "true", "yes")
