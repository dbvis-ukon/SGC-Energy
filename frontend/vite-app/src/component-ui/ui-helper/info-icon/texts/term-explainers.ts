import {TranslationPath} from "../../../../translation-handler/translations.ts";
import type {ExplainerKey} from "./index.ts";


/** Translated terms that open an explainer when rendered via `ExplainerTerm`. */
export const termExplainers: Partial<Record<TranslationPath, ExplainerKey>> = {
    "measureLabels.heating": "heating_pipes",
    "scenario.custom_tech_mix_label": "technology_mix",
    "scenario.custom_retrofit_label": "retrofit_progress",
    "scenario.custom_injection": "injection_point",
    "scenario.scenario_group_annual": "energy_costs",
    "scenario.scenario_cost_total": "annual_costs",
    "scenario.cluster_opex": "energy_costs",
    "scenario.building_opex": "energy_costs",
    "scenario.baseline_heat_demand": "heat_demand",
    "scenario.tooltip_building_heat_demand_per_sqm": "heat_demand",
    "retroFitResult.specific_demand": "heat_demand",
    "retroFitResult.specific_demand_short": "heat_demand",
};
