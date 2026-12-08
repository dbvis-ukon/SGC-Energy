from app.constants.network_defaults import DN_ALL
from app.data_models.input_grid_model import NetworkParams, InputUserNetwork


def annuity(beta: int | float, delta: float) -> float:
    """Annuity factor: converts total investment to equivalent annual cost."""
    if delta == 0:
        return 1.0 / beta
    return delta * (1 + delta)**beta / ((1 + delta)**beta - 1)


def service_connection_eur(param: NetworkParams) -> float:
    """Service connection price per building of the cluster reference DN (€)."""
    return DN_ALL[param.dn_reference['cluster'].reference]["service_connection"]


def compute_x_retro_existing(
    user_input: InputUserNetwork | None,
    demvertex_all: set[int],
) -> dict[int, float]:
    """Cluster's already-renovated fraction, from x_retro_lb overrides.

    Shared by model building (subtracted in costs_retrofit/costs_retrofit_fix) and
    postprocessing (so displayed investment costs match what the solver actually paid for).
    """
    if user_input is None:
        return {}
    cluster_specs = {c.id: c for c in user_input.cluster}
    x_retro_existing: dict[int, float] = {}
    for b in demvertex_all:
        spec = cluster_specs.get(b)
        lb = spec.x_retro_lb if (spec and spec.x_retro_lb is not None) else user_input.x_retro_lb
        if lb is not None:
            x_retro_existing[b] = lb
    return x_retro_existing
