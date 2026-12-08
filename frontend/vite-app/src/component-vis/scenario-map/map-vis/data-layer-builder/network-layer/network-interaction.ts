import {layerInteraction} from "../../style-helper/map-interaction-types.ts";
import {IdClickHandler} from "../../../contexts/interaction/interaction-types.ts";


export const getNodeInteraction = (): layerInteraction => {

    const onClickId: IdClickHandler = (layerId, edgeId) => {
        console.log("clicked: ", layerId, edgeId);
    }

    return {
        pickable: true,
        onClickId
    }
}

export const getEdgeInteraction = (): layerInteraction => {

    const onClickId: IdClickHandler = (layerId, edgeId) => {
        console.log("clicked: ", layerId, edgeId);
    }

    return {
        pickable: true,
        onClickId
    }
}