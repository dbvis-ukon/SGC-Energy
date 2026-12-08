import {
    CleanRetrofitOutput,
    InputHouseDataResponse,
    MeasureCatalogResponse,
    RetrofitDataResponse
} from "../../api-handler/optimization-data-types.ts";
import {getEnergyDemandColor, getEnergyTextColor} from "../helper/display-helper.ts";
import React from "react";

import RetrofitBuildingProfile from "./RetrofitBuildingProfile.tsx";
import RetrofitKpiTiles, {KpiTile} from "./RetrofitKpiTiles.tsx";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";
import {ExplainerInfoText} from "../../component-ui/ui-helper/info-icon/ExplainerInfo.tsx";
import {ExplainerTerm} from "../../component-ui/ui-helper/info-icon/ExplainerTerm.tsx";


interface RetrofitSolutionOverviewProps {
    currSolution: CleanRetrofitOutput | undefined
    currHouse: InputHouseDataResponse | undefined
    currMeasures: RetrofitDataResponse | undefined
    measureCatalog?: MeasureCatalogResponse
    supply: "dh" | "hp"
    onSupplyChange: (supply: "dh" | "hp") => void
}


const RetrofitSolutionOverview: React.FC<RetrofitSolutionOverviewProps> = (
    {
        currSolution,
        currHouse,
        currMeasures,
        measureCatalog,
        supply,
        onSupplyChange,
    }: RetrofitSolutionOverviewProps
) => {

    const {t, tl, numberFormatHelper} = useTranslationContext();

    const rf = tl.retroFitResult;
    const u = tl.units;

    const demandPill = (value: number, small = false) => (
        <span style={{
            background: getEnergyDemandColor(value),
            color: getEnergyTextColor(getEnergyDemandColor(value)),
            padding: small ? "0 6px" : "2px 8px",
            borderRadius: 999,
            fontWeight: 500,
            display: "inline-block",
        }}>
            {numberFormatHelper(value, 0)} {t(u.kwh_pa_sqm)}
        </span>
    );

    // Saving as a signed reduction, e.g. "−1.234 kWh/a".
    const reduction = (saving: number, digits: number, unit: string) =>
        `${saving >= 0 ? "−" : "+"}${numberFormatHelper(Math.abs(saving), digits)} ${unit}`;

    const euro = (v: number) => `${numberFormatHelper(v, 0)} ${t(u.euro)}`;
    const euroYear = (v: number) => `${numberFormatHelper(v, 0)} ${t(u.euro_year_short)}`;
    const years = (v: number | null) => v == null ? "–" : `${numberFormatHelper(v, 1)} ${t(u.years)}`;

    const isDh = supply === "dh";
    const pick = <T, >(dh: T, hp: T): T => isDh ? dh : hp;

    const tiles: KpiTile[] = !currSolution ? [] : [
        {
            label: <ExplainerTerm term={rf.specific_demand}/>,
            value: demandPill(currSolution.new.Q_outg_year_per_sqm),
            change: reduction(currSolution.new.savings_total_energy_per_cent * 100, 0, t(u.percent)),
            sub: <>{t(rf.old)} {demandPill(currSolution.old.Q_outg_year_per_sqm, true)}</>,
        },
        {
            label: t(rf.costs_renovation),
            value: euro(currSolution.new.costs_total),
            sub: `${t(rf.cost_fixed_plus)} ${euro(currSolution.fix.total)}`,
        },
        {
            label: <>
                <ExplainerInfoText info="energy_costs" display="underline">
                    {t(rf.energy_costs_year)}
                </ExplainerInfoText> (
                <button
                    onClick={() => onSupplyChange(isDh ? "hp" : "dh")}
                    style={{
                        border: "none",
                        background: "none",
                        padding: 0,
                        font: "inherit",
                        color: "inherit",
                        cursor: "pointer",
                    }}
                >
                    {t(isDh ? rf.heating_dh : rf.heating_hp)} ⇄
                </button>
                )
            </>,
            value: euroYear(pick(currSolution.new.energy_costs_year_dh, currSolution.new.energy_costs_year_hp)),
            change: reduction(
                pick(currSolution.new.savings_energy_costs_year_dh, currSolution.new.savings_energy_costs_year_hp),
                0, t(u.euro_year_short)
            ),
            sub: `${t(rf.old)} ${euroYear(pick(currSolution.old.energy_costs_year_dh, currSolution.old.energy_costs_year_hp))}`,
        },
        {
            label: <ExplainerInfoText info="amortization" display="underline">
                {t(rf.amortization_excl_fix)}
            </ExplainerInfoText>,
            value: years(pick(currSolution.new.amortization_dh, currSolution.new.amortization_hp)),
            sub: `${t(isDh ? rf.heating_hp : rf.heating_dh)} `
                + years(pick(currSolution.new.amortization_hp, currSolution.new.amortization_dh)),
        },
    ];

    return (
        <RetrofitBuildingProfile
            currHouse={currHouse}
            currMeasures={currMeasures}
            transmission={currSolution?.transmission}
            measureCatalog={measureCatalog}
        >
            {tiles.length > 0 && <RetrofitKpiTiles tiles={tiles}/>}
        </RetrofitBuildingProfile>
    )
}

export default RetrofitSolutionOverview;
