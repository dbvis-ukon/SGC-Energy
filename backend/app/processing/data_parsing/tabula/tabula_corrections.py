from app.processing.data_parsing.tabula.tabula_types import TabulaBuildingData

# Building (variant code without variant number) -> corrected fields
TABULA_CORRECTIONS: dict[str, dict[str, str]] = {
    # TABULA calculates a pitched roof (area only on Roof_1)
    "DE.N.MFH.02.Gen.ReEx.001": {"attic_cond": "C", "roof_type": "TR"},
    "DE.N.TH.07.Gen.ReEx.001": {"attic_cond": "C", "roof_type": "TR"},
}


# Overwrites inconsistent TABULA codes in place, classification stays unchanged.
def apply_tabula_corrections(tabula_data: list[TabulaBuildingData]) -> None:
    for b in tabula_data:
        b.update(TABULA_CORRECTIONS.get(b["building_variant_code"].rsplit(".", 1)[0], {}))
