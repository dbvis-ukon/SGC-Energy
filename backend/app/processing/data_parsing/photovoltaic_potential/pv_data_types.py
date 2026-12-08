"""
Field mapping for the Baden-Württemberg Solardachkataster (roof-segment layer).

There is no official field documentation. Everything below was reverse-engineered
from the LUBW/Solarkataster website text and checked against sample rows.

---------------------------------------------------------------------------
GLOSSARY (Deutsch -> English, in this dataset's context)
---------------------------------------------------------------------------

Ertrag            = yield / energy output.
                    It always means the ELECTRICAL ENERGY (in kWh) that
                    the PV system would deliver into your house/grid over one year.
                    It is the net value after all losses: module efficiency,
                    inverter, cabling, shading. It is not the sunlight hitting
                    the roof; that is "Einstrahlung".
                    Website formula:
                      Ertrag = Einstrahlung * PV-Fläche * Systemwirkungsgrad (14.65 %)
                               * Performance Ratio (82.5 %)

Einstrahlung      = irradiation: solar energy arriving per m² (kWh/m²/year).
                    This is the INPUT. Ertrag is the OUTPUT.

kWp (Kilowatt Peak) = rated module power under standard test conditions.
                    It is a size measure: "how big is the system".
                    1 module = 440 Wp = 0.44 kWp.

kWh/kWp           = "spezifischer Ertrag" (specific yield): kWh produced per year
                    per kWp installed. It describes how good the LOCATION is,
                    independent of system size. In BW it is typically about 900–1100.

Aufständerung     = rack mounting: modules tilted up on frames (20° here), used on
                    flat roofs (< 10° slope). The suffix "A" in field names means
                    "aufgeständert" = racked variant. It does NOT mean "area".

flush / dachparallel = modules lying flat on the roof surface (no racks).
                    Fields with no "A" suffix describe this variant.

Solarthermie      = solar thermal: collectors that heat water, not electricity.
                    The suffix "T" means Thermie. It does NOT mean temperature.

kristallin        = crystalline silicon modules (the default module type).
                    The "K" in ErtKwP_K / ErtKwhaK most likely means this
                    (older versions probably also had thin-film "D" = Dünnschicht).

Eignung           = suitability (class 1 = best).
Schatten / Verschattung = shading.
Neigung           = tilt / slope.    Ausrichtung = orientation / azimuth.
pro Jahr (a)      = per year ("ha" in "ErtKwha" = "h" of kWh + "a" for annum).

---------------------------------------------------------------------------
INVALID vs. UNSUITABLE ROOFS  (see classify_roof_segments() at the bottom)
---------------------------------------------------------------------------

There are two very different kinds of "zero" rows. Don't treat them the same.

1) NO DATA  (Eignung = 8, RoofID = -1)
   No roof plane could be detected for this footprint, so nothing was modeled.
   Possible causes: the building is not in the surface model (e.g. built after
   the laser scan), the roof is hidden under trees, or the point cloud is unusable.
   Every row seen so far shows the same fingerprint:
       RoofID = -1, Slope = -1, Aspect = -1, Irradiatio = 0, Schatten = 0,
       all areas / yields / percentages = 0, Area3D ≈ Area (no tilt known)
   -> The zeros here are MISSING VALUES, not measurements. Shading = 0 does NOT
      mean "unshaded". Convert to NaN (see clean_sentinel_values()).
   -> Only geometry, Area and BuildingID are meaningful.
   Examples: [190216], [190247], [190249], [190300], [190310], [190311]

2) UNSUITABLE  (Eignung = 6)
   The roof WAS modeled correctly, but it is not worth using for PV:
   too much shade, too little sun, or too small for even one module.
   Slope, Aspect, Irradiatio and Schatten are REAL measured values. Only the
   yield/area fields are set to 0 because no system would be planned.
       [190214]: Spitzdach, Schatten 68.81 %, Irradiatio 276 kWh/m²/a
       [190301]: Flachdach, Schatten 74.67 %, Irradiatio 319, PercentMs 13.99 %
   -> Keep these. "This roof is shaded and useless for PV" is valid information.
   Caveat: some class-6 rows still have a small Yield > 0 (e.g. [189536]: 101 kWh).

Classes 4, 5 and 7 have not appeared in the samples yet. Check them with:
    pd.crosstab(df.Eignung, df.RoofID == -1)
    df.groupby("Eignung")[["PercentMs", "Schatten", "Irradiatio", "Power"]].describe()
"""
from typing import TypedDict

from app.processing.data_parsing.plots.plot_types import Base2DGeometryType


class PvPotentialBaseData(TypedDict):
    roof_segment_id: int  # -1 = no roof plane detected (no data)
    common_building_id: int  # useful later for matching it to our building data

    # Specific Data
    roof_type: str  # 'Flachdach' | 'Spitzdach'
    roof_tilt_deg: float  # Neigung, -1 = undefined (NaN after cleaning)
    roof_azimuth_deg: float  # Ausrichtung, 180 = South, -1 = undefined (NaN after cleaning)

    roof_area_2d_m2: float  # footprint area
    roof_area_3d_m2: float  # sloped surface area

    pv_is_rack_mounted: int  # Aufständerung, 1 = tilted racks
    pv_suitability_class: int  # Eignung PV, 1 = best, 6 = unsuitable, 8 = no data
    solar_thermal_suitability_class: int  # Eignung Solarthermie, same scale

    usable_area_pv_flush_m2: float  # ≈ 5 m² per kWp
    usable_area_pv_racked_m2: float  # ≈ 9.5 m² per kWp
    usable_area_solar_thermal_m2: float

    irradiation_kwh_per_m2_per_year: float  # Einstrahlung, 0 on no-data rows (NaN after cleaning)
    shading_loss_flush_pct: float  # Verschattung
    shading_loss_racked_pct: float  # Verschattung aufgeständert

    relative_yield_flush_pct: float  # % of best possible (≈ 1115 kWh/kWp)
    relative_yield_racked_pct: float
    energy_yield_per_kwp_flush_kwh_per_kwp_per_year: float
    energy_yield_per_kwp_racked_kwh_per_kwp_per_year: float
    energy_yield_total_flush_kwh_per_year: float
    energy_yield_total_racked_kwh_per_year: float

    installable_peak_power_kwp: float
    energy_yield_chosen_kwh_per_year: float  # main result column
    module_count: int  # 440 Wp modules
    co2_savings_kg_per_year: float


class PvPotentialData(Base2DGeometryType, PvPotentialBaseData):
    pass


SOLAR_POTENTIAL_GDF_KEY_MAPPING = {

    # ------------------------------------------------------------------
    # GEOMETRY & IDS
    # ------------------------------------------------------------------

    # The shapely geometry for rendering and later matching (has to be POLYGON).
    "geometry": "geometry",

    # Roof segment index WITHIN a building: counts up from 0 per building.
    # -1 = no roof plane could be detected -> "no data" row (always Eignung = 8).
    #   [190216]: RoofID -1, Eignung 8, everything else 0 / -1
    "RoofID": "roof_segment_id",

    # Building id. Doesn't match ALKIS or similar, so it's only used to group
    # the roof segments of one building.
    "BuildingID": "common_building_id",

    # ------------------------------------------------------------------
    # ROOF SHAPE
    # ------------------------------------------------------------------

    # Dachtyp: 'Flachdach' (flat roof) or 'Spitzdach' (pitched roof).
    # No-data rows (Eignung 8) are labeled 'Flachdach' by default. Don't trust
    # the label there.
    "RoofType": "roof_type",

    # Neigung = tilt of the roof plane in degrees (0 = flat, 90 = vertical).
    # -1 = undefined (no plane could be fitted; always the case when RoofID = -1).
    "Slope": "roof_tilt_deg",

    # Ausrichtung = compass direction the roof plane faces, in degrees.
    #   0/360 = North, 90 = East, 180 = South (ideal), 270 = West.
    # -1 = undefined (no-data rows, possibly also some flat roofs).
    "Aspect": "roof_azimuth_deg",

    # Grundfläche = 2D footprint area of the roof segment, projected from above (m²).
    # Identical to 'Shape_Area' of the polygon. Valid even on no-data rows.
    "Area": "roof_area_2d_m2",

    # Real sloped surface area in 3D (m²). Always >= the 2D area.
    #   Formula: Area3D = Area / cos(Slope)
    #   Check [189519]: 30.41 / cos(25.55°) = 33.71  -> Area3D = 33.71 ✓
    # On no-data rows it is ≈ Area, because no tilt is known.
    "Area3D": "roof_area_3d_m2",

    # ------------------------------------------------------------------
    # SUITABILITY & MOUNTING
    # ------------------------------------------------------------------

    # Aufständerung = are the PV modules rack-mounted (tilted up at 20°)?
    #   1 = yes (racked variant is the one used for Power / Yield)
    #   0 = no, modules lie flush on the roof
    # Rule from website: roof tilt < 10° -> racked; >= 10° -> flush.
    #   Check [189610]: Flachdach but Slope 12.06° -> Aufstd = 0 ✓
    # Always 0 on no-data rows (Eignung 8), even though they are "Flachdach".
    "Aufstd": "pv_is_rack_mounted",

    # Eignung (PV) = PV suitability class, 1 = best. Driven mainly by the relative
    # yield (PercentMs / PercentMsA). Values seen in samples:
    #   1 ≈ 90 %+ of max yield   (sehr gut / very good)
    #   2 ≈ 79–89 %              (gut / good)
    #   3 ≈ 68–78 %              (geeignet / suitable)
    #   4, 5 = not seen yet, presumably further graded suitability
    #   6 = NOT SUITABLE: roof modeled, but too shaded / too small.
    #       Slope, Aspect, Irradiatio, Schatten are real values; yields are 0.
    #       [190301]: Schatten 74.67 %, PercentMs 13.99 %
    #   7 = not seen yet, unknown
    #   8 = NO DATA: no roof plane detected (RoofID = -1). All values are
    #       placeholders (0 / -1). See module docstring.
    "Eignung": "pv_suitability_class",

    # Eignung Solarthermie = same scale, but for solar thermal collectors.
    # Independent of PV suitability:
    #   [189610]: Eignung = 3 (PV ok) but Eignung_T = 6 (thermal unsuitable)
    # 8 = no data, same rows as Eignung = 8.
    "Eignung_T": "solar_thermal_suitability_class",

    # ------------------------------------------------------------------
    # USABLE AREAS (after subtracting chimneys, dormers, heavily shaded parts)
    # ------------------------------------------------------------------

    # PV-Fläche (dachparallel) = area usable for PV modules lying FLUSH on the roof (m²).
    # Based on the 3D area, so it can exceed the 2D 'Area':
    #   [189520]: PvArea 22.61 > Area 22.06, but < Area3D 24.64 ✓
    # Packing density ≈ 5 m² per kWp  ->  flush kWp = PvArea / 5
    "PvArea": "usable_area_pv_flush_m2",

    # PV-Fläche (aufgeständert) = area usable for RACK-MOUNTED PV (m²).
    # Racks need gaps between rows (so rows don't shade each other), so
    # density is lower, often ≈ 9.5 m² per kWp:
    #   [189625]: 10.98 / 9.5 = 1.156 kWp -> Power = 1.156 ✓
    # (Not always 9.5, e.g. [189517] is ≈ 5.5; possibly orientation-dependent.)
    # 0 on pitched roofs, since they are never racked.
    "PvAreaA": "usable_area_pv_racked_m2",

    # Fläche Solarthermie = area usable for solar thermal collectors (m²).
    "PvAreaT": "usable_area_solar_thermal_m2",

    # ------------------------------------------------------------------
    # SUN & SHADE (input side)
    # ------------------------------------------------------------------

    # Einstrahlung = mean annual solar irradiation on the roof segment,
    # shading already included (kWh per m² per year).
    # Website range for unshaded max: 1149.6 – 1325.6 kWh/m²/a; dataset max 1304.94 fits.
    # 0 = no data (Eignung 8). A real roof never gets exactly 0;
    # even heavily shaded ones get ~250–350 ([190214]: 276.41).
    "Irradiatio": "irradiation_kwh_per_m2_per_year",

    # Verschattung = share of the yearly sunlight lost to shading by trees,
    # buildings, mountains, roof structures (%).
    #   [189520]: 0.07 %  = practically unshaded
    #   [189536]: 47.5 %  = half the sun is blocked -> Eignung 6
    #   [190301]: 74.67 % = three quarters blocked -> Eignung 6
    # CAUTION: 0 on no-data rows means "unknown", NOT "unshaded".
    "Schatten": "shading_loss_flush_pct",

    # Verschattung (aufgeständert) = same, for the racked variant. Usually higher,
    # because tilted rows shade each other:
    #   [189517]: flush 18.17 %, racked 24.73 %
    # Not always meaningful when Aufstd = 0 (sometimes 0, sometimes filled,
    # e.g. [190214]: Schatten 68.81 but SchattenA 0).
    "SchattenA": "shading_loss_racked_pct",

    # ------------------------------------------------------------------
    # ERTRAG = ELECTRICAL ENERGY OUTPUT (output side)
    # ------------------------------------------------------------------
    # Naming pattern of the originals:
    #   Ert   = Ertrag (energy yield)
    #   KwP   = per kWp installed   |   Kwha = kWh per year (total)
    #   K     = kristallin (crystalline modules)
    #   A     = aufgeständert (racked)  / no A = flush
    #
    # Core relation:  annual kWh = installed kWp * kWh per kWp
    # All of these are 0 for unsuitable (6) and no-data (8) rows.
    # ------------------------------------------------------------------

    # Relative yield = how good this roof is compared to the BEST possible roof
    # (%; "Ms" probably = Maximalstrahlung / maximum).
    # The 100 % reference ≈ 1115 kWh/kWp:
    #   ErtKwP_K = PercentMs / 100 * 1115
    #   Check [189518]: 85.22 % * 1115 = 950.2  -> ErtKwP_K = 950.22 ✓
    #   Check [189520]: 87.46 % * 1115 = 975.2  -> ErtKwP_K = 975.20 ✓
    # Still filled on some unsuitable rows ([190301]: 13.99 %), 0 on no-data rows.
    "PercentMs": "relative_yield_flush_pct",

    # Same for the racked variant:
    #   PercentMsA / PercentMs == ErtKwP_KA / ErtKwP_K
    #   [189518]: 91.21 / 85.22 = 1.0703  and  1017.06 / 950.22 = 1.0703 ✓
    "PercentMsA": "relative_yield_racked_pct",

    # Ertrag pro kWp (kristallin, dachparallel) = SPECIFIC yield, FLUSH:
    # kWh of electricity produced per year for every 1 kWp installed.
    # Describes location quality, not system size.
    #   [189520]: 975.2 kWh per kWp per year (good)
    "ErtKwP_K": "energy_yield_per_kwp_flush_kwh_per_kwp_per_year",

    # Ertrag pro kWp (kristallin, aufgeständert) = SPECIFIC yield, RACKED.
    # Usually higher than flush on flat roofs, because 20° tilt catches more sun:
    #   [189518]: flush 950.22 -> racked 1017.06 (+7 %)
    "ErtKwP_KA": "energy_yield_per_kwp_racked_kwh_per_kwp_per_year",

    # Ertrag kWh pro Jahr (kristallin, dachparallel) = TOTAL annual electricity
    # if the usable area were covered with FLUSH modules (kWh/year).
    #   Formula: ErtKwhaK = (PvArea / 5) * ErtKwP_K
    #   Check [189518]: (44.18 / 5) * 950.22 = 8.836 kWp * 950.22 = 8396 kWh ✓
    #   Check [189517]: (5.11 / 5) * 771.9  = 788.9 kWh  (≈ 788.2) ✓
    "ErtKwhaK": "energy_yield_total_flush_kwh_per_year",

    # Ertrag kWh pro Jahr (kristallin, aufgeständert) = TOTAL annual electricity
    # with RACKED modules (kWh/year).
    #   Formula: ErtKwhaKA = Power * ErtKwP_KA
    #   Check [189518]: 4.6505 kWp * 1017.06 = 4729.8 kWh ✓
    # Note [189518]: racked gives LESS total energy (4730 vs 8396 kWh) because
    # row spacing means fewer modules fit, even though each kWp yields more.
    "ErtKwhaKA": "energy_yield_total_racked_kwh_per_year",

    # ------------------------------------------------------------------
    # FINAL RESULT FOR THE CHOSEN VARIANT
    # (racked if Aufstd = 1, flush if Aufstd = 0)
    # ------------------------------------------------------------------

    # Installierbare Leistung = installable peak power of the chosen variant (kWp).
    # Basically "how big a system fits on this segment".
    #   flush:  Power ≈ PvArea / 5      [189519]: 28.93 / 5 = 5.786 ✓
    #   racked: Power ≈ PvAreaA / 9.5   [189625]: 10.98 / 9.5 = 1.156 ✓
    "Power": "installable_peak_power_kwp",

    # Ertrag = final annual electricity yield of the CHOSEN variant (kWh/year).
    #   Aufstd = 1 -> Yield == ErtKwhaKA   [189625]: 1140.83 == 1140.83 ✓
    #   Aufstd = 0 -> Yield == ErtKwhaK    [189610]:  880.65 ==  880.65 ✓
    # CAUTION: can be > 0 even on unsuitable roofs (Eignung 6), where all Ert*
    # fields are 0:  [189536]: Yield = 101.01. Filter by suitability if needed.
    # >>> This is the main "how much electricity would I get" column. <<<
    "Yield": "energy_yield_chosen_kwh_per_year",

    # Modulanzahl = number of 440 Wp modules (1.74 m × 1.12 m) that fit.
    # Comes from an actual layout, so Power / ModuleCoun ≈ 0.45–0.46, not exactly 0.44.
    "ModuleCoun": "module_count",

    # CO2-Einsparung = CO2 emissions avoided per year by this electricity,
    # probably in KILOGRAMS (website text says tonnes, but numbers suggest kg).
    #   Formula: CO2Savings = Yield * 0.46 kg/kWh (German grid mix factor)
    #   Check [189518]: 4729.86 * 0.46 = 2175.7 -> CO2Savings 2175.74 ✓
    # Set to 0 for unsuitable roofs.
    "CO2Savings": "co2_savings_kg_per_year",
}
