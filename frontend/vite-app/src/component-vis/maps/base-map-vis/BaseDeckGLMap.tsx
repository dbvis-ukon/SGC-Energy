import React, {useCallback, useRef} from "react";
import {DeckProps, MapView, MapViewState, ViewStateChangeParameters} from "@deck.gl/core";
import DeckGL, {DeckGLRef} from "@deck.gl/react";
import {useLayerContext} from "../helper-components/layer-context/LayerContextManager.tsx";


interface DeckGLBasicMapProps {
    onLoad?: () => void,
}


const DeckGLBasicMap: React.FC<DeckGLBasicMapProps> = ({
    onLoad,
}) => {

    const {
        initViewState,
        applyViewStateConstraints,
        layers,
    } = useLayerContext()

    const deckRef = useRef<DeckGLRef>(null);

    const getCursor: NonNullable<DeckProps['getCursor']> = ({isDragging, isHovering}) => {
        if (isDragging) return 'grabbing';
        if (isHovering) return 'pointer';
        return 'grab';
    };

    const onViewStateChange = useCallback(
        <T extends MapViewState>({viewState}: ViewStateChangeParameters<T>): void => {
            const constrained = applyViewStateConstraints(viewState);
            // Imperatively push the constrained state onto the Deck instance
            deckRef.current?.deck?.setProps({viewState: constrained});
        },
        [applyViewStateConstraints]
    );

    return (
        <>
            <DeckGL
                ref={deckRef}
                style={{ width: '100%', height: '100%' }}
                views={new MapView({repeat: false})}
                controller={true} // settings for zoom etc. are in the viewState
                initialViewState={initViewState}
                onViewStateChange={onViewStateChange}
                getCursor={getCursor}
                layers={layers}
                onAfterRender={onLoad}
            />
        </>
    );
};
export default DeckGLBasicMap;
