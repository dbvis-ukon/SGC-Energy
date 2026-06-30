import React, {useMemo} from "react";


import {
    CleanRetrofitCostType,
    RetrofitEnvelopeResponse
} from "../../api-handler/optimization-data-types.ts";

import '../retrofit-calculator/retrofit.css';
//import RetrofitSolutionCurve from "./RetrofitSolutionCurve.tsx";
import RankedUpgradeViewer from "./RetrofitSolutionRankedUpgradeViewer.tsx";
import {useTranslationContext} from "../../translation-handler-context/translation-context.tsx";
import RetrofitSolutionOverview from "./RetrofitSolutionOverview.tsx";
import RetrofitSolutionHeating from "./RetrofitSolutionHeating.tsx";
import RetrofitChartWrapper from "./chart/RetrofitChartWrapper.tsx";


interface RetrofitSolutionViewerProps {
    currSolution: CleanRetrofitCostType | undefined
    settingCustomValues: boolean,
    loadingSolution: boolean,
}



const RetrofitSolutionViewer: React.FC<RetrofitSolutionViewerProps> = (
    {
        currSolution,
        settingCustomValues,
        loadingSolution
    }: RetrofitSolutionViewerProps
) => {

    const { t, tl } = useTranslationContext();

    //console.log("rerender_Viewer")

    const sortedMeasures = useMemo(() => {
        if (currSolution == undefined) return [];

        const envlMeasures = Object.keys(currSolution.envl).map((key) => ({
            key, measure: currSolution.envl[key as keyof RetrofitEnvelopeResponse],
        }));
        return [...envlMeasures, { key: 'heating', measure: currSolution.heating }, { key: 'fix', measure: currSolution.fix }]
            .filter(({ measure }) => measure.eff_savings_per_euro != null && measure.costs_total > 0)
            .sort((a, b) =>
                (b.measure.eff_savings_per_euro ?? 0) - (a.measure.eff_savings_per_euro ?? 0)
            );
    }, [currSolution]);

    return (
        <div style={{ position: "relative", display: "center", padding: "0.5rem 1.5rem", width: "100%" }}>
            { currSolution === undefined || settingCustomValues || loadingSolution ? (

                    <div className="card solution"
                         style={{ display: "flex", position: "relative", width: "100%", alignItems: "center"}}>
                        <h2>
                            {loadingSolution ?
                                t(tl.retroFitResult.retrofit_load)
                                : t(tl.retroFitResult.retrofit_select)
                            }
                        </h2>
                    </div>
            ) : (
                <>
                    <div className="cards mt-5">
                        <h2 className="section-title">{t(tl.retroFitResult.demand_overview)}</h2>
                        <div className="card solution">
                            <RetrofitSolutionOverview currSolution={currSolution} />
                        </div>
                    </div>

                    <div className="mt-5">
                        <h2 className="section-title">{t(tl.retroFitResult.prio_actions)}</h2>
                        <p style={{ fontSize: 13, color: "#aaa", fontStyle: "italic", marginTop: -8, marginBottom: 8 }}>
                            {t(tl.retroFitResult.prio_actions_sub)}
                        </p>
                        <div className="card solution">
                            <RankedUpgradeViewer sortedMeasures={sortedMeasures} />
                        </div>
                    </div>

                    <div className="cards mt-5">
                        <h2 className="section-title">{t(tl.retroFitResult.heating_estimate)}</h2>
                        <p style={{ fontSize: 13, color: "#aaa", fontStyle: "italic", marginTop: -8, marginBottom: 8 }}>
                            {t(tl.retroFitResult.heating_estimate_sub)}
                        </p>
                        <div className="card solution">
                            <RetrofitSolutionHeating currSolution={currSolution}/>
                        </div>
                    </div>

                    <div className="card solution mt-5">
                        <RetrofitChartWrapper
                            currSolution={currSolution}
                            sortedMeasures={sortedMeasures}
                        ></RetrofitChartWrapper>
                    </div>
                </>
            )}
        </div>
    );
};


export default RetrofitSolutionViewer;