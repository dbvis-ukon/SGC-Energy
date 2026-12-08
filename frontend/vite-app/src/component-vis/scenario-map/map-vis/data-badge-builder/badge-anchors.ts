import {BadgeAnchor, badgeKey} from "./badge-helper.ts";
import {useScopeState} from "../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {clusterIdOf} from "../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {useMemo} from "react";
import {DataStatus} from "../../../../global-data-handler/data-helper.ts";
import {useDataMappingContext} from "../../contexts/data/derived/DataMappingContextManager.tsx";
import {useScenarioParameterState} from "../../contexts/data/parameter-context/ScenarioParameterContext.tsx";

export function useBadgeAnchors(): BadgeAnchor[] {
    const {scope} = useScopeState();
    const {dataMappingStatus, clusterCentroids} = useDataMappingContext();
    const {customEditing} = useScenarioParameterState();

    const activeClusterId = clusterIdOf(scope);

    return useMemo(() => {

        const clusterAnchors: BadgeAnchor[] = [];
        //const quarterAnchors: BadgeAnchor[] = [];

        const customEditOverride: boolean = customEditing.active;

        if (dataMappingStatus === DataStatus.ready) {
            for (const [id, clusterCentroid] of Object.entries(clusterCentroids)) {
                clusterAnchors.push({
                    key: badgeKey('cluster', id),
                    kind: 'cluster' as const,
                    id,
                    position: [clusterCentroid[0], clusterCentroid[1]] as [number, number],
                    hidden: !customEditOverride && id === activeClusterId, // custom prevents them from disappearing
                })
            }
        }
        return clusterAnchors;
    }, [customEditing.active, dataMappingStatus, clusterCentroids, activeClusterId]);
}