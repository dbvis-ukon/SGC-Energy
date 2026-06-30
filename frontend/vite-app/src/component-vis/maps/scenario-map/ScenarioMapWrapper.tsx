import {TabNode} from "flexlayout-react";
import React, {useEffect, useState} from "react";
import {useLayout} from "../../../component-ui/flex-layout/flex-layout-context/LayoutManagerContext.tsx";
import LoadingOverlay from "../../../component-pages/LoadingOverlay/LoadingOverlay.tsx";
import {useTranslationContext} from "../../../translation-handler-context/translation-context.tsx";
import {LayerProvider} from "../helper-components/layer-context/LayerContextManager.tsx";
import DeckGLBasicMap from "../base-map-vis/BaseDeckGLMap.tsx";


interface BasicMapProps {
    currNode: TabNode;
}

const ScenarioMapWrapper: React.FC<BasicMapProps> = ({currNode}: BasicMapProps) => {

    const {changeName} = useLayout();
    const {t, tl} = useTranslationContext();

    useEffect(() => {
        changeName(currNode.getId(), t(tl.scenario.title));
    }, [t]);


    const [loading, setLoading] = useState(true);


    return (
        <>
            <LayerProvider>
                <div style={{position: 'relative', height: '100%', width: '100%', overflow: "hidden"}}>
                    <LoadingOverlay visible={loading}/>
                    <DeckGLBasicMap onLoad={() => setLoading(false)}></DeckGLBasicMap>
                </div>
            </LayerProvider>
        </>
    )
};


export default ScenarioMapWrapper;