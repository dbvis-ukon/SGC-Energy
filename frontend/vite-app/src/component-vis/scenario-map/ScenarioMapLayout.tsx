import {useCallback, useEffect, useRef, useState} from "react";
import ScenarioMapSidebarWrapper from "./features/sidebar/ScenarioMapSidebarWrapper.tsx";
import MapLoadingOverlay from "./map-vis/style-helper/loading-overlay/MapLoadingOverlay.tsx";
import DeckGLBasicMap from "./base-map-vis/BaseDeckGLMap.tsx";
import {MapEncodingProvider} from "./contexts/interaction/encoding-context/MapEncodingContextManager.tsx";
import {LayerProvider} from "./map-vis/LayerContextManager.tsx";

import {MapThemeProvider} from "./contexts/interaction/theme-context/MapThemeContextManager.tsx";
import {HoverProvider} from "./contexts/interaction/HoverContext.tsx";
import {PointerPositionProvider} from "./contexts/interaction/PointerPositionContext.tsx";
import {MapCameraProvider} from "./contexts/camera/MapCameraContextManager.tsx";
import {BadgeOverlay} from "./map-vis/data-badge-builder/BadgeOverlay.tsx";
import {MapLoadingState, useMapLoadingState} from "./map-vis/style-helper/loading-overlay/map-loading-helper.ts";
import MapOptionStack from "./features/option-panels/MapOptionStack.tsx";
import MapAttribution from "./features/option-panels/info/MapAttribution.tsx";
import MapLegend from "./features/option-panels/info/MapLegend.tsx";
import {SidebarStateProvider, useSidebarState} from "./features/sidebar/SidebarStateContext.tsx";


const FULL_SIDEBAR_WIDTH = 450;
const COLLAPSED_SIDEBAR_WIDTH = 48;

const ScenarioMapContent = () => {
    const [deckGlMapLoading, setDeckGlMapLoading] = useState<boolean>(false);
    const {sidebarCollapsed, setSidebarCollapsed} = useSidebarState();

    // track the available width, so the open sidebar never gets wider than the screen
    // (otherwise its left edge incl. the collapse button is clipped on narrow phones)
    const containerRef = useRef<HTMLDivElement>(null);
    const [containerWidth, setContainerWidth] = useState<number>(Infinity);
    useEffect(() => {
        const el = containerRef.current;
        if (!el) return;
        const observer = new ResizeObserver(([entry]) => setContainerWidth(entry.contentRect.width));
        observer.observe(el);
        return () => observer.disconnect();
    }, []);

    const currSideBarWidth = sidebarCollapsed
        ? COLLAPSED_SIDEBAR_WIDTH
        : Math.max(COLLAPSED_SIDEBAR_WIDTH, Math.min(FULL_SIDEBAR_WIDTH, containerWidth));

    // Stable identity — otherwise it changes DeckGL's onAfterRender prop every render.
    const handleMapLoad = useCallback(() => setDeckGlMapLoading(false), []);

    const currLoadingState: MapLoadingState = useMapLoadingState(deckGlMapLoading);

    return (
        <div ref={containerRef} style={{position: 'relative', height: '100%', width: '100%', overflow: 'hidden'}}>
            <ScenarioMapSidebarWrapper
                sideBarWidth={currSideBarWidth}
                sidebarCollapsed={sidebarCollapsed}
                setSidebarCollapsed={setSidebarCollapsed}
            />

            {/* Representing Loading states */}
            <MapLoadingOverlay currLoadingState={currLoadingState}/>

            <DeckGLBasicMap onLoad={handleMapLoad}>
                <BadgeOverlay/>
                {/*<MapTooltip/>*/}
            </DeckGLBasicMap>


            {/* one stack, top-right: back · compass · display options */}
            <MapOptionStack
                sideBarWidth={currSideBarWidth}
            />

            <MapLegend/>
            <MapAttribution/>
        </div>
    );
};

const ScenarioMapLayout = () => {
    return (
        <MapThemeProvider>
            <MapEncodingProvider>
                <HoverProvider>
                    <PointerPositionProvider>
                        {/* outside the camera, which keeps a fitted quarter clear of the open sidebar */}
                        <SidebarStateProvider>
                            <MapCameraProvider>
                                <LayerProvider>
                                    <ScenarioMapContent/>
                                </LayerProvider>
                            </MapCameraProvider>
                        </SidebarStateProvider>
                    </PointerPositionProvider>
                </HoverProvider>
            </MapEncodingProvider>
        </MapThemeProvider>
    )
};


export default ScenarioMapLayout;