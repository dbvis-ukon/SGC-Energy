# Non-residential buildings misclassified as TABULA type; ids differ between DB runs
EXCLUDED_ADDRESSES: set[tuple[str, int]] = {("Bodanstraße", 1)}

# Missing street segments in the simplified backend street network
MANUAL_STREET_NETWORK_PATCHES: list[tuple[int, int]] = [(154, 905), (383, 651)]
