import React from "react";
import {ClusterDataInfo} from "../../../contexts/data/derived/data-info-content-helper.ts";

import "./cluster-badge.css"
import {BadgeIcon} from "../icons/BadgeIcon.tsx";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";

interface ClusterBadgeBodyProps {
    content: ClusterDataInfo | undefined;
}


const ClusterBadgeBodyBase: React.FC<ClusterBadgeBodyProps> = (
    {
        content
    }) => {

    const {t, tl, numberFormatHelper} = useTranslationContext()

    if (!content) {
        //console.log("no content!", content);
        return null;
    }   // anchor exists, nothing to show yet

    //console.log(content)

    return (
        <div className="badge badge--cluster">
            <div className="badge__header">
                {content.icons && content.icons.map((iconProps, index) => (
                        <BadgeIcon
                            key={index}
                            iconKey={iconProps.iconKey}
                            value={iconProps.value}
                            label={iconProps.value !== undefined && iconProps.value !== -1 ?
                                numberFormatHelper((iconProps.value * 100), 0)
                                + t(tl.units.percent)
                                : undefined
                            }
                        />
                    )
                )}
            </div>
            <div style={{alignSelf: 'center'}}>
                {content.icons && content.icons.some((iconProps) => iconProps.value === -1) && (
                    <span>Auto-Determine Optimal</span>
                )}
            </div>


            {/*{content.text.length > 0 && (*/}
            {/*    <dl className="badge__metrics">*/}
            {/*        {content.text.map(m => (*/}
            {/*            <div key={m.label} className="badge__metric">*/}
            {/*                <dt className="badge__metric-label">{m.label}</dt>*/}
            {/*                /!* tabular-nums keeps digits from shifting as values change *!/*/}
            {/*                <dd className="badge__metric-value">{m.value}</dd>*/}
            {/*            </div>*/}
            {/*        ))}*/}
            {/*    </dl>*/}
            {/*)}*/}
        </div>
    );
};

export const ClusterBadgeBody = React.memo(ClusterBadgeBodyBase);
