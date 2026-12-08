import React, {useMemo, useState} from "react";


import {
    CleanRetrofitOutput,
    InputHouseDataResponse,
    MeasureCatalogResponse,
    RetrofitDataResponse,
    RetrofitEnvelopeResponse,
    RetrofitMeasureSummary
} from "../../api-handler/optimization-data-types.ts";

import '../retrofit-calculator/retrofit.css';
//import RetrofitSolutionCurve from "./RetrofitSolutionCurve.tsx";

import RetrofitSolutionOverview from "./RetrofitSolutionOverview.tsx";
import RetrofitSolutionHeating from "./RetrofitSolutionHeating.tsx";
import RetrofitSolutionHeatLoss from "./RetrofitSolutionHeatLoss.tsx";
import RetrofitChartWrapper from "./chart/RetrofitChartWrapper.tsx";
import RetrofitCard from "./RetrofitCard.tsx";
import {ExplainerInfoIcon} from "../../component-ui/ui-helper/info-icon/ExplainerInfo.tsx";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";


interface RetrofitSolutionViewerProps {
    currSolution: CleanRetrofitOutput | undefined
    currHouse: InputHouseDataResponse | undefined,
    currMeasures: RetrofitDataResponse | undefined,
    measureCatalog?: MeasureCatalogResponse,
    settingCustomValues: boolean,
    loadingSolution: boolean,
}


const RetrofitSolutionViewer: React.FC<RetrofitSolutionViewerProps> = (
    {
        currSolution,
        currHouse,
        currMeasures,
        measureCatalog,
        settingCustomValues,
        loadingSolution
    }: RetrofitSolutionViewerProps
) => {

    const {t, tl} = useTranslationContext();
    const [supply, setSupply] = useState<"dh" | "hp">("dh");

    //console.log("rerender_Viewer")

    const sortedMeasures = useMemo(() => {
        if (currSolution == undefined) return [];

        const envlMeasures = Object.keys(currSolution.envl).map((key) => ({
            key, measure: currSolution.envl[key as keyof RetrofitEnvelopeResponse],
        }));
        return [...envlMeasures, {key: 'heating', measure: currSolution.heating}]
            .filter((m): m is { key: string, measure: RetrofitMeasureSummary } =>
                m.measure != null && m.measure.eff_savings_per_euro != null && m.measure.costs_total > 0)
            .sort((a, b) =>
                (b.measure.eff_savings_per_euro ?? 0) - (a.measure.eff_savings_per_euro ?? 0)
            );
    }, [currSolution]);

    return (
        <div className="retrofit-viewer-padding" style={{position: "relative", width: "100%"}}>
            {/* current state needs only currHouse; the rest waits for a solution */}
            {currHouse && (
                <RetrofitCard title={t(tl.retroFitResult.building_overview)} className="retrofit-overview-card">
                    <RetrofitSolutionOverview
                        currSolution={currSolution}
                        currHouse={currHouse}
                        currMeasures={currMeasures}
                        measureCatalog={measureCatalog}
                        supply={supply}
                        onSupplyChange={setSupply}
                    />
                </RetrofitCard>
            )}

            {currSolution === undefined || settingCustomValues || loadingSolution ? (

                <div className="card solution mt-5"
                     style={{display: "flex", position: "relative", width: "100%", alignItems: "center"}}>
                    <h2>
                        {loadingSolution ?
                            t(tl.retroFitResult.retrofit_load)
                            : t(tl.retroFitResult.retrofit_select)
                        }
                    </h2>
                </div>
            ) : (
                <>
                    <RetrofitSolutionHeatLoss transmission={currSolution.transmission}/>

                    <RetrofitCard
                        title={t(tl.retroFitResult.prio_actions)}
                        subtitle={<>
                            {t(tl.retroFitResult.prio_actions_sub)}{" "}
                            <ExplainerInfoIcon info="measure_order"/>
                        </>}
                    >
                        <RetrofitChartWrapper
                            currSolution={currSolution}
                            sortedMeasures={sortedMeasures}
                            supply={supply}
                        />
                    </RetrofitCard>

                    <RetrofitCard
                        title={t(tl.retroFitResult.heating_estimate)}
                        subtitle={<>
                            {t(tl.retroFitResult.heating_estimate_sub)}{" "}
                            <ExplainerInfoIcon info="heating_feasibility" variant="warning"/>
                        </>}
                    >
                        <RetrofitSolutionHeating currSolution={currSolution}/>
                    </RetrofitCard>

                    <div style={{fontSize: 12, color: "var(--color-text-tertiary, #6b7280)", marginTop: 8}}>
                        {t(tl.retroFitResult.prices_net_vat)}
                    </div>
                </>
            )}
        </div>
    );
};


export default RetrofitSolutionViewer;