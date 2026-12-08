import React, {useState} from "react";
import {Spin} from 'antd';
import {LoadingOutlined} from '@ant-design/icons';
import {MapLoadingState} from "./map-loading-helper.ts";

import "./Loading.css"

const LOADING_TEXT: Record<MapLoadingState, string> = {
    [MapLoadingState.none]: '',
    [MapLoadingState.baseMapLoading]: 'Loading map…',
    [MapLoadingState.baseDataLoading]: 'Loading map data…',
    [MapLoadingState.scenarioLoading]: 'Loading scenario…',
};


export interface MapLoadingOverlayProps {
    currLoadingState: MapLoadingState
}

const MapLoadingOverlay: React.FC<MapLoadingOverlayProps> = (
    {
        currLoadingState
    }) => {


    const visible = currLoadingState !== MapLoadingState.none;

    // Keep the last real message so the label doesn't blank out mid-fade.
    const [lastText, setLastText] = useState(LOADING_TEXT[MapLoadingState.baseMapLoading]);
    if (visible && LOADING_TEXT[currLoadingState] !== lastText) {
        setLastText(LOADING_TEXT[currLoadingState]);
    }

    return (
        <div
            className={`loading-overlay${visible ? ' is-visible' : ''}`}
            role="status"
            aria-live="polite"
            aria-hidden={!visible}
        >
            <div className="loading-overlay__content">
                <Spin indicator={<LoadingOutlined style={{fontSize: 48}} spin/>}/>
                <div className="loading-overlay__text" key={lastText}>
                    {lastText}
                </div>
            </div>
        </div>
    );
};


export default MapLoadingOverlay;


