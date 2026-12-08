import {BaseDisplayText} from "../../interaction/interaction-types.ts";
import {IconProps} from "../../../map-vis/data-badge-builder/icons/icon-helper.ts";

export interface ClusterDataInfo {
    title: string; // mainly clusterId
    text: BaseDisplayText[];
    icons: IconProps[];
    targetCoord: { // used for interactions and flyTo
        latitude: number;
        longitude: number;
    }
}

/** Map from cluster id */
export type ClusterContentLookup = Record<string, ClusterDataInfo>;

export const simplifyTechnologyShare = (shareValue: number, isHpShare: boolean) => {

    //console.log(shareValue, isHpShare, shareValue < 0, shareValue > 1);
    if (shareValue < 0) {
        return {"hpShare": -1, "dhShare": -1}
    } else if (shareValue > 1) {
        shareValue = 1; // clamp to upper bound
    }


    const newShareValue = +shareValue.toFixed(3);
    const counterShareValue = 1 - newShareValue;
    // problem is we don't have exact 0 values, so we clamp here from the smaller value
    return {
        "hpShare": isHpShare ? newShareValue : counterShareValue,
        "dhShare": isHpShare ? counterShareValue : newShareValue
    }

}