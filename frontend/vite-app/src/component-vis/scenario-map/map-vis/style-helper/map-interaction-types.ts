import {IdClickHandler} from "../../contexts/interaction/interaction-types.ts";

export type layerInteraction = {
    pickable: boolean;
    onClickId?: IdClickHandler;
};