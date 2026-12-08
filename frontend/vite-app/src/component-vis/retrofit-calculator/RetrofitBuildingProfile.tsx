import React, {useMemo} from "react";
import {
    InputHouseDataResponse,
    MeasureCatalogResponse,
    RetrofitDataResponse,
    RetrofitTransmission,
} from "../../api-handler/optimization-data-types.ts";

import RetrofitBuildingPortrait, {
    RetrofitPortraitCaption,
    RetrofitPortraitLegend
} from "./RetrofitBuildingPortrait.tsx";
import {buildPortraitEnvelope, PortraitEnvelope} from "./portrait-envelope.ts";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";

interface RetrofitBuildingProfileProps {
    currHouse: InputHouseDataResponse | undefined;
    currMeasures?: RetrofitDataResponse;
    transmission?: RetrofitTransmission;  // set once a solution exists: adds target house
    measureCatalog?: MeasureCatalogResponse;
    children?: React.ReactNode;           // rendered below the houses
}

// Whether any element carries insulation or a measure, so the legend needs the insulation swatch.
const hasMeasures = (envelope: PortraitEnvelope | undefined): boolean =>
    !!envelope && Object.values(envelope).some((el) =>
        el.insulation.length > 0 || el.spec != null || el.dExisting > 0);


const RetrofitBuildingProfile: React.FC<RetrofitBuildingProfileProps> = ({
                                                                             currHouse,
                                                                             currMeasures,
                                                                             transmission,
                                                                             measureCatalog,
                                                                             children,
                                                                         }: RetrofitBuildingProfileProps) => {

    const {t, tl} = useTranslationContext();

    const oldEnvelope = useMemo(
        () => currHouse
            ? buildPortraitEnvelope(currHouse, currMeasures, transmission, "old", measureCatalog) : undefined,
        [currHouse, currMeasures, transmission, measureCatalog]
    );
    const newEnvelope = useMemo(
        () => currHouse && transmission
            ? buildPortraitEnvelope(currHouse, currMeasures, transmission, "new", measureCatalog) : undefined,
        [currHouse, currMeasures, transmission, measureCatalog]
    );

    if (!currHouse || !oldEnvelope) {
        return (
            <span style={{fontSize: 13, color: "#888"}}>
                {t(tl.retroFitResult.no_building_data)}
            </span>
        );
    }

    return (
        <div>
            <div style={{maxWidth: newEnvelope ? 600 : 268, margin: "0 auto"}}>
                <div style={{display: "flex", flexWrap: "wrap", alignItems: "flex-start", justifyContent: "center", gap: 24}}>
                    <RetrofitBuildingPortrait
                        currHouse={currHouse}
                        envelope={oldEnvelope}
                        label={newEnvelope ? t(tl.retroFitResult.old) : undefined}
                    />
                    {newEnvelope && (
                        // marker for the scroll to the target state after a calculation (RetrofitWrapper)
                        <div className="retrofit-portrait-new">
                            <RetrofitBuildingPortrait
                                currHouse={currHouse}
                                envelope={newEnvelope}
                                label={t(tl.retroFitResult.new)}
                            />
                        </div>
                    )}
                </div>
                <RetrofitPortraitCaption currHouse={currHouse}/>
                <RetrofitPortraitLegend showInsulation={hasMeasures(oldEnvelope) || hasMeasures(newEnvelope)}/>
            </div>

            {children}
        </div>
    );
};

export default RetrofitBuildingProfile;
