import React, {useEffect, useMemo, useState} from "react";
import {
    BuildingToStreetNodeLookup,
    IndexedStreetEdgeData,
    IndexedStreetNodeData
} from "../api-handler/optimization-data-types.ts";
import {currentData, DataStatus, makeIndexable, resolveStatus} from "./data-helper.ts";
import {useScopeState} from "./semantic-scope/SemanticScopeContextManager.tsx";
import {isScopeAtLeast, ScopeLevel} from "./semantic-scope/scope-levels.ts";
import {TimeLogger} from "../logging/time-logger.ts";
import {getOptStreetNetwork} from "../api-handler/optimization-data-requests.ts";


export type GraphNetworkDataPayload = {
    streetNodes: IndexedStreetNodeData;
    streetEdges: IndexedStreetEdgeData;
    buildingToStreetNodeLookup: BuildingToStreetNodeLookup;
    providerToStreetNodeLookup: Record<number, number>;
    networkEdgeSegments: Record<number, number[]>;
    houseConnectionSegments: Record<number, Record<number, number[]>>;
};

interface GraphNetworkDataContextProps extends GraphNetworkDataPayload {
    graphNetworkDataStatus: DataStatus;
}


// Stable references so memos behave
const EMPTY_GRAPH_NETWORK_DATA_PAYLOAD: GraphNetworkDataPayload = Object.freeze({
    streetNodes: Object.freeze({}),
    streetEdges: Object.freeze({}),
    buildingToStreetNodeLookup: Object.freeze({}),
    providerToStreetNodeLookup: Object.freeze({}),
    networkEdgeSegments: Object.freeze({}),
    houseConnectionSegments: Object.freeze({}),
});

const GraphNetworkDataContext = React.createContext<GraphNetworkDataContextProps | undefined>(undefined);

export const useGraphNetworkDataContext = () => {
    const context = React.useContext(GraphNetworkDataContext);
    if (!context) {
        throw new Error("useGraphNetworkDataContext must be used within a GraphNetworkDataProvider");
    }
    return context;
};

export const GraphNetworkDataProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {

    // TODO: add a getter interface that receives signatures similar to scope and based on that returns the graph to be displayed
    // this belongs in a derived context that cahnges based on our data here

    const {scope} = useScopeState();
    // check every render as reacting to scope is too slow
    const currQuarterId: string | null = isScopeAtLeast(scope, ScopeLevel.ClusterOverview) ? scope.quarterId : null;

    // store as one combined, keyed data state
    const [keyedStore, setKeyedStore] = useState<{ key: string, data: GraphNetworkDataPayload } | null>(null);

    // Tracking Failure states
    const [failed, setFailed] = useState<string | null>(null);


    useEffect(() => {
        if (currQuarterId === null) return;
        setFailed(prev => (prev === currQuarterId ? null : prev));
        let cancelled = false;

        (async () => {
            const timeLogger = new TimeLogger();
            try {
                console.log("[Graph Network Data Provider] fetching data…");
                const newStreetNetworkData = await getOptStreetNetwork(currQuarterId);
                timeLogger.log("[Graph Network Data Provider] fetching time")

                if (cancelled) return;

                //console.log(newStreetNetworkData);

                setKeyedStore({
                    key: currQuarterId,
                    data: {
                        streetNodes: makeIndexable(newStreetNetworkData.nodes, "node_id"),
                        streetEdges: makeIndexable(newStreetNetworkData.edges, "edge_id"),
                        buildingToStreetNodeLookup: newStreetNetworkData.building_to_street_node,
                        providerToStreetNodeLookup: newStreetNetworkData.provider_to_street_node,
                        networkEdgeSegments: newStreetNetworkData.network_edge_segments,
                        houseConnectionSegments: newStreetNetworkData.hc_segments,
                    }
                })

                timeLogger.log("[Graph Network Data Provider] Finished Processing!")

            } catch (error) {
                if (cancelled) return;
                setFailed(currQuarterId)
                console.error("[Graph Network Data Provider] Error loading data:", error);
            }
        })()// define function and call it immediately

        return () => {
            cancelled = true;
        };
    }, [currQuarterId]);

    const currStatus: DataStatus = resolveStatus(currQuarterId, keyedStore, failed);
    const currData = currentData(currQuarterId, keyedStore);

    const value = useMemo(() => ({
        ...(currData ?? EMPTY_GRAPH_NETWORK_DATA_PAYLOAD),
        graphNetworkDataStatus: currStatus,
    }), [currData, currStatus]);

    return <GraphNetworkDataContext.Provider value={value}>
        {children}
    </GraphNetworkDataContext.Provider>;
};


////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////
// Beware, there be Dragons...

/*
export const getNetworkOverviewLayers = (
    nodes: IndexedStreetNodeData,
    edges: IndexedStreetEdgeData,
    buildingToStreetNode: Record<number, number>,
    providerToStreetNode: Record<number, number>,
    injectionNodeIds: Set<number>,
    showFullNetwork: boolean,
    isHighlighted: IsHighlighted,
    triggerKey: (layerId: string) => string,
    onHoverId?: IdHoverHandler,
    onClickId?: IdClickHandler,
    // "Individuell" scenario only: street node ids where the user rejected DH injection —
    // shown as a muted gray bullseye ring instead of the default black, so a change made here is
    // visible on the map at a glance
    rejectedDhNodeIds?: Set<number>,
    // only street edges an actual network edge (CleanEdgeInput/CleanEdgeOutput) runs along —
    // undefined draws every edge in `edges` (fallback, should not normally happen)
    networkStreetEdgeIds?: Set<number>,
    // overrides the default muted-gray edge color — used by the carrier filter to tint every
    // (already-filtered) edge with that carrier's color, e.g. when only "Strom"/"Wärme" is shown
    edgeColor?: Color,
    // street edge id -> total parallel cables/pipes running along it (already summed across every
    // network edge sharing that segment) — when given, edge width scales with this count instead
    // of staying fixed; undefined (the 'all' filter) keeps the fixed base width
    edgeParallelCounts?: Map<number, number>,
    // building connection points (building_to_street_node) to actually draw — only the active
    // (hovered/selected) cluster's, same as clusterHouseConnectionLayer, rather than every
    // building's node the instant showFullNetwork is on. undefined draws none.
    activeClusterBuildingNodeIds?: Set<number>,
) => {

    // building connection points are drawn beneath the (opaque) buildings layer, so they
    // disappear once covered; provider/injection points stay in their own layer, drawn above
    // the buildings so they remain visible landmarks
    const buildingNodePointFeatures: MapPointFeatureType[] = []
    const providerNodePointFeatures: MapPointFeatureType[] = []
    const edgePathFeatures: MapPathFeatureType[] = []

    // only draw building/provider connection points — the remaining nodes are just routing
    // waypoints along the shortest path and add visual clutter without meaning of their own
    const providerNodeIds = new Set<number>(Object.values(providerToStreetNode))
    const buildingNodeIds = new Set<number>(Object.values(buildingToStreetNode))

    for (const node of Object.values(nodes)) {
        const isProvider = providerNodeIds.has(node.node_id)
        const isBuilding = buildingNodeIds.has(node.node_id)
        if (!isProvider && !isBuilding) continue

        // providers stay solid black and a bit larger to stand out; house connections are
        // muted gray so the many building points don't visually dominate the network.
        const isInjection = injectionNodeIds.has(node.node_id)
        const color: Color = isProvider ? [0, 0, 0] : [110, 110, 110, 200]
        const radius = isInjection ? 1.5 : (isProvider ? 1 : 0.5)

        const targetFeatures = isProvider ? providerNodePointFeatures : buildingNodePointFeatures

        targetFeatures.push({
            id: String(node.node_id),
            kind: "point",
            geometry: node.coord,
            color,
            lineColor: color,
            lineWidth: 0,
            radius,
        })

        // injection nodes (grid feed-in) additionally get a bullseye ring: a separate,
        // larger, unfilled circle with a visible gap to the solid dot above. Gray instead of
        // black wherever the user rejected DH injection here, as a visible "changed" marker.
        if (isInjection) {
            const isDhRejected = rejectedDhNodeIds?.has(node.node_id) ?? false
            const ringColor: Color = isDhRejected ? [150, 150, 150] : [0, 0, 0]
            providerNodePointFeatures.push({
                id: String(node.node_id),
                kind: "point",
                geometry: node.coord,
                color: [0, 0, 0, 0], // transparent fill — only the stroke ring is visible
                lineColor: ringColor,
                lineWidth: 0.4, // meters — scales with radius when zooming, unlike a fixed pixel width
                radius: radius * 2,
            })
        }
    }


    for (const edge of Object.values(edges)) {
        if (networkStreetEdgeIds && !networkStreetEdgeIds.has(edge.edge_id)) continue

        const coords: LineCoords = edge.node_ids.map((nodeId: number) => {
            return nodes[nodeId].coord
        })

        const baseWidth = 0.6
        // scales with parallel cable/pipe count on this segment, single-carrier filters only
        const parallelCount = edgeParallelCounts?.get(edge.edge_id)
        const width = parallelCount ? baseWidth * parallelCount : baseWidth

        edgePathFeatures.push({
            id: String(edge.edge_id),
            kind: "path",
            geometry: coords,
            // muted gray by default, less dominant on top of the other layers — overridden per carrier filter
            color: edgeColor ?? [90, 90, 90, 160],
            width,
        })
    }


    // the toggle hides the whole network except injection nodes, which should always stay
    // visible as landmarks — both the solid dot and its bullseye ring share the node's id
    const visibleProviderFeatures = showFullNetwork
        ? providerNodePointFeatures
        : providerNodePointFeatures.filter(f => injectionNodeIds.has(Number(f.id)))
    const visibleBuildingFeatures = activeClusterBuildingNodeIds
        ? buildingNodePointFeatures.filter(f => activeClusterBuildingNodeIds.has(Number(f.id)))
        : []
    const visibleEdgeFeatures = showFullNetwork ? edgePathFeatures : []

    const providerNodeLayer = getPointLayer({
        pointFeatures: visibleProviderFeatures,
        layerId: nodeLayerId,
        isHighlighted,
        highlightFillColor: [155, 155, 155], // just for testing
        highlightLineColor: [155, 155, 155],
        triggerKey: triggerKey(nodeLayerId),
        onHoverId,
        onClickId,
        radiusUnits: "meters",
        // meters (not pixels) so the injection-node ring's stroke scales together with its
        // radius when zooming, instead of staying a constant, disproportionately thin pixel width
        lineWidthUnits: "meters",
    })

    // separate layer so it can be drawn beneath the (opaque) buildings layer, unlike the
    // provider layer above which should stay visible on top
    const buildingNodeLayer = getPointLayer({
        pointFeatures: visibleBuildingFeatures,
        layerId: buildingNodeLayerId,
        isHighlighted,
        highlightFillColor: [155, 155, 155], // just for testing
        highlightLineColor: [155, 155, 155],
        triggerKey: triggerKey(buildingNodeLayerId),
        onHoverId,
        onClickId,
        radiusUnits: "meters",
        lineWidthUnits: "meters",
    })

    const edgeLayer = getPathLayer({
        pathFeatures: visibleEdgeFeatures,
        layerId: edgeLayerId,
        isHighlighted,
        highlightColor: [200, 200, 200, 255], // just for testing
        triggerKey: triggerKey(edgeLayerId),
        onHoverId,
        onClickId,
        widthUnits: "meters",
        hasRoundedEnd: true,
    })

    return [providerNodeLayer, buildingNodeLayer, edgeLayer]
}


// House-connection ("last mile") segments for exactly one active cluster (hovered or selected).
// segmentCounts is expected to already exclude any street edge also used by the backbone network
// (see LayerContextManager.tsx) — house connections "merge into" a network edge once they reach
// it, so drawing both there would just create overlapping, z-order-dependent visual clutter for
// no new information. What's left is genuinely new: the last stretch to each individual house.
export const getClusterHouseConnectionLayer = (
    nodes: IndexedStreetNodeData,
    edges: IndexedStreetEdgeData,
    clusterId: number | undefined,
    segmentCounts: Record<number, number> | undefined,
    edgeColor: Color | undefined,
    isHighlighted: IsHighlighted,
    triggerKey: string,
    onHoverId?: IdHoverHandler,
    onClickId?: IdClickHandler,
) => {
    const pathFeatures: MapPathFeatureType[] = []

    if (clusterId !== undefined) {
        for (const [streetEdgeIdStr, count] of Object.entries(segmentCounts ?? {})) {
            const streetEdgeId = Number(streetEdgeIdStr)
            const edge = edges[streetEdgeId]
            if (!edge) continue

            const coords: LineCoords = edge.node_ids.map((nodeId: number) => nodes[nodeId].coord)
            const baseWidth = 0.6

            pathFeatures.push({
                id: String(streetEdgeId),
                kind: "path",
                geometry: coords,
                color: edgeColor ?? [90, 90, 90, 160],
                width: baseWidth * count,
            })
        }
    }

    return getPathLayer({
        pathFeatures,
        layerId: clusterHouseConnectionLayerId,
        isHighlighted,
        highlightColor: [200, 200, 200, 255],
        triggerKey,
        widthUnits: "meters",
        hasRoundedEnd: true,
        onHoverId,
        onClickId,
    })
}





// which energy carrier's network edges are shown on the map — 'all' draws every network edge
export type NetworkCarrierFilter = 'all' | 'elec' | 'dh';

// solver can return epar counts like 1e-7 instead of an exact 0 — anything below this isn't a
// real parallel cable/pipe
const EPAR_EPSILON = 1e-4;

// providers aren't branching edges, so h_supply/h_return is always a plain number
const dhValueToNumber = (value: number | { f_in: number, f_out: number }): number =>
    typeof value === 'number' ? value : value.f_out;

const pushField = (lines: BaseDisplayText[], format: (v: number) => string, value: number, label: string, unit: string) => {
    lines.push({label, value: `${format(value)} ${unit}`});
};

const pushDhField = (lines: BaseDisplayText[], format: (v: number) => string, value: DirectionDHType | undefined, supplyLabel: string, returnLabel: string, unit: string) => {
    if (!value) return;
    pushField(lines, format, dhValueToNumber(value.h_supply), supplyLabel, unit);
    pushField(lines, format, dhValueToNumber(value.h_return), returnLabel, unit);
};

// a house-connection path is ordered provider->house; everything up to and including the last
// street edge shared with the active network is the bundled part, so only what's left after that
// tap point is the free-standing "last mile" worth drawing. No overlap at all -> draw the full path.
const getVisibleHcPath = (path: number[], activeStreetEdgeIds: Set<number>): number[] => {
    let tapIndex = -1;
    for (let i = 0; i < path.length; i++) {
        if (activeStreetEdgeIds.has(path[i])) tapIndex = i;
    }
    return path.slice(tapIndex + 1);
};

* // street nodes where a provider actually injects electricity/district heat from the
    // outside grid — not just any transformer/substation provider node. layerNetworkData (not
    // currNetworkData) so injection nodes are still recognizable (bullseye styling, clickable)
    // during the "Individuell" preview before the first solve, same reasoning as streetNodeToProvider
    const injectionNodeIds = useMemo(() => {
        const ids = new Set<number>()
        if (!layerNetworkData) return ids
        for (const provider of layerNetworkData.providers) {
            if (!provider.injection_elec && !provider.injection_dh) continue
            const streetNodeId = providerToStreetNodeLookup[provider.id]
            if (streetNodeId !== undefined) ids.add(streetNodeId)
        }
        return ids
    }, [layerNetworkData, providerToStreetNodeLookup]);

    // hovering or selecting an injection node temporarily reveals the whole network (nodes +
    // edges), even while the manual toggle is off — and stays revealed for as long as the
    // node remains selected, not just during the hover itself
    const isInjectionNodeIn = useCallback((ids?: Set<string>) => {
        if (!ids) return false;
        for (const id of ids) {
            if (injectionNodeIds.has(Number(id))) return true;
        }
        return false;
    }, [injectionNodeIds]);

    const injectionNodeActive = isInjectionNodeIn(highlights.get(nodeLayerId)) || isInjectionNodeIn(selections.get(nodeLayerId));
    const effectiveShowFullNetwork = showStreetNetwork || injectionNodeActive;

    // street node id -> its provider — layerNetworkData (not currNetworkData) so this also works
    // during the "Individuell" preview before the first solve, where it falls back to baseNetwork's
    // CleanProviderInput (no injload/costs yet, just the injection_elec/dh capability flags) —
    // still not the Ist-Zustand toggle itself, same as the building popup
    const streetNodeToProvider = useMemo(() => {
        const map: Record<number, CleanProviderOutput | CleanProviderInput> = {}
        if (!layerNetworkData || showBaseNetwork) return map
        for (const provider of layerNetworkData.providers) {
            const streetNodeId = providerToStreetNodeLookup[provider.id]
            if (streetNodeId !== undefined) map[streetNodeId] = provider
        }
        return map
    }, [layerNetworkData, showBaseNetwork, providerToStreetNodeLookup]);

    // separate from streetNodeToProvider above, whose popup lookup deliberately stays empty
    // during Ist-Zustand / before the first solve — the hover tooltip only needs a title, which
    // baseNetwork's CleanProviderInput can supply even then, so it always falls back to that
    const tooltipProviderLookup = useMemo(() => {
        const map: Record<number, CleanProviderOutput | CleanProviderInput> = {}
        const source = currNetworkData ?? baseNetwork;
        if (!source) return map
        for (const provider of source.providers) {
            const streetNodeId = providerToStreetNodeLookup[provider.id]
            if (streetNodeId !== undefined) map[streetNodeId] = provider
        }
        return map
    }, [currNetworkData, baseNetwork, providerToStreetNodeLookup]);

    // source vs. distribution is static network topology, invariant to the solve — only
    // CleanProviderInput carries it, so look it up by id from baseNetwork regardless of scenario
    const providerSourceById = useMemo(() => {
        const map: Record<number, boolean> = {}
        for (const provider of baseNetwork?.providers ?? []) map[provider.id] = provider.source
        return map
    }, [baseNetwork]);

    const selectedNodeId = [...(selections.get(nodeLayerId) ?? [])][0];

    const selectedNodeWorldCoord: Coord | undefined = useMemo(() => {
        if (!selectedNodeId) return undefined;
        return streetNodes[selectedNodeId]?.coord;
    }, [selectedNodeId, streetNodes]);

    // whether the currently selected node's DH-injection flag should be editable in place —
    // "Individuell" only, and only for a node that's actually a DH injection candidate in the
    // first place (toggling a site that never could inject DH would be meaningless)
    const canEditSelectedNodeInjectionDh = (provider: CleanProviderOutput | CleanProviderInput) =>
        selectedScenarioOption === ScenarioOption.custom && !showBaseNetwork && provider.injection_dh;

    // the override only applies while actually editing "Individuell" — outside that mode
    // userInput.provider may still hold a leftover override from an earlier edit, but it has no
    // effect on other scenarios, so their tooltip/popup must keep showing the base capability
    const getEffectiveInjectionDh = (provider: CleanProviderOutput | CleanProviderInput): boolean => {
        if (selectedScenarioOption !== ScenarioOption.custom || showBaseNetwork) return provider.injection_dh;
        return userInput.provider.find(p => p.id === provider.id)?.injection_dh ?? provider.injection_dh;
    };

    // general fields (title + the two boolean flags) mirrored from the tooltip, plus the
    // remaining CleanProviderOutput fields not already shown there — injload/costs only exist
    // post-solve (CleanProviderOutput), so they're skipped during the pre-solve "Individuell"
    // preview, where streetNodeToProvider holds plain CleanProviderInput entries instead. The DH
    // line itself is left out here whenever it's editable — selectedNodeInjectionDhRow (below)
    // renders that exact same row in-place, but with a clickable Ja/Nein value instead of plain text.
    const selectedNodePopupContent: TooltipContent | undefined = useMemo(() => {
        if (!selectedNodeId) return undefined;
        const provider = streetNodeToProvider[Number(selectedNodeId)];
        if (!provider) return undefined;

        // distribution nodes (source === false) get a sparse popup: physical state only,
        // and only while the nonlinear solve toggle is on — nothing else applies to them
        if (!providerSourceById[provider.id]) {
            const lines: BaseDisplayText[] = [];
            if (useNonLinearModel && 'injload' in provider) {
                const format = (v: number) => numberFormatHelper(v, 2);
                if (provider.U !== undefined) pushField(lines, format, provider.U, t(tl.scenario.tooltip_injection_voltage), t(tl.units.kv));
                pushDhField(lines, format, provider.p, t(tl.scenario.tooltip_injection_pressure_supply), t(tl.scenario.tooltip_injection_pressure_return), t(tl.units.bar));
                pushDhField(lines, format, provider.T, t(tl.scenario.tooltip_injection_temp_supply), t(tl.scenario.tooltip_injection_temp_return), t(tl.units.celsius));
            }
            return {title: `${t(tl.scenario.tooltip_distribution_point_title)} ${provider.id}`, lines};
        }

        const lines: BaseDisplayText[] = [];
        if (!canEditSelectedNodeInjectionDh(provider)) {
            lines.push({
                label: t(tl.scenario.tooltip_injection_dh),
                value: provider.injection_dh ? t(tl.scenario.bool_yes) : t(tl.scenario.bool_no)
            });
        }
        lines.push({
            label: t(tl.scenario.tooltip_injection_elec),
            value: provider.injection_elec ? t(tl.scenario.bool_yes) : t(tl.scenario.bool_no)
        });
        if ('injload' in provider) {
            // no ">1 is noise" guard here, unlike the building popup — these are in MW/M€, where
            // a small but real value (e.g. 0.3 M€) is common and must not be mistaken for negligible
            const format = (v: number) => numberFormatHelper(v, 2);
            pushField(lines, format, provider.injload.elec, t(tl.scenario.tooltip_injection_load_elec), t(tl.units.mw));
            pushField(lines, format, provider.injload.dh, t(tl.scenario.tooltip_injection_load_dh), t(tl.units.mw));
            pushField(lines, format, provider.costs.trafo, t(tl.scenario.scenario_cost_trafo), t(tl.units.m_euro_long));
            pushField(lines, format, provider.costs.pump, t(tl.scenario.scenario_cost_pump), t(tl.units.m_euro_long));

            // U/p/T only at the injection source; p/T additionally require active DH
            if (providerSourceById[provider.id]) {
                if (provider.U !== undefined) pushField(lines, format, provider.U, t(tl.scenario.tooltip_injection_voltage), t(tl.units.kv));
                if (getEffectiveInjectionDh(provider)) {
                    pushDhField(lines, format, provider.p, t(tl.scenario.tooltip_injection_pressure_supply), t(tl.scenario.tooltip_injection_pressure_return), t(tl.units.bar));
                    pushDhField(lines, format, provider.T, t(tl.scenario.tooltip_injection_temp_supply), t(tl.scenario.tooltip_injection_temp_return), t(tl.units.celsius));
                }
            }
        }

        return {
            title: `${t(tl.scenario.tooltip_injection_point_title)} ${provider.id}`,
            lines,
        };
    }, [selectedNodeId, streetNodeToProvider, providerSourceById, selectedScenarioOption, showBaseNetwork, userInput.provider, useNonLinearModel, numberFormatHelper, t, tl]);

    // renders in the exact same label/value row slot the static "Wärmenetz" line would otherwise
    // occupy (see selectedFixTec check above) — MapPopup.tsx puts this first, ahead of
    // the remaining plain lines, matching where injection_dh used to sit in that array
    const selectedNodeInjectionDhRow = useMemo(() => {
        if (!selectedNodeId) return undefined;
        const provider = streetNodeToProvider[Number(selectedNodeId)];
        if (!provider || !canEditSelectedNodeInjectionDh(provider)) return undefined;

        const allowed = getEffectiveInjectionDh(provider);

        return {
            label: t(tl.scenario.tooltip_injection_dh),
            allowed,
            // rejecting flips allowed -> false; re-allowing flips it back — passing the CURRENT
            // `allowed` value as the new "rejectDh" flag does exactly that in one line
            onToggle: () => console.log("change injection")
            //setProviderInjectionDh(provider.id, allowed),
};
}, [selectedNodeId, selectedScenarioOption, showBaseNetwork, streetNodeToProvider, userInput.provider, t, tl]);

const closeSelectedNodePopup = useCallback(() => {
    updateSelectionForLayer(nodeLayerId, [], 'replace');
}, [updateSelectionForLayer]);

// "Individuell" only — street nodes where the user rejected DH injection, so the map can
// mark them with a gray ring instead of the default black one
const rejectedDhNodeIds = useMemo(() => {
    const ids = new Set<number>();
    if (selectedScenarioOption !== ScenarioOption.custom || showBaseNetwork) return ids;
    for (const [nodeIdStr, provider] of Object.entries(streetNodeToProvider)) {
        if (provider.injection_dh && !getEffectiveInjectionDh(provider)) {
            ids.add(Number(nodeIdStr));
        }
    }
    return ids;
}, [streetNodeToProvider, selectedScenarioOption, showBaseNetwork, userInput.provider]);

// whichever network edges (CleanEdgeInput/CleanEdgeOutput) actually carry epar data for the
// currently viewed scenario — falls back to baseNetwork (existing/Bestand epar) whenever the
// view has no solved output yet, e.g. the "Individuell" preview before its first solve, or
// any other scenario that hasn't been solved yet
const carrierSourceEdges: (CleanEdgeInput | CleanEdgeOutput)[] | undefined =
    layerNetworkData?.edges ?? baseNetwork?.edges;

// networkEdgeSegments narrowed down to the network edges matching the active carrier filter —
// 'all' keeps everything, 'elec'/'dh' keep only edges with at least one parallel cable/pipe
const filteredNetworkEdgeSegments = useMemo(() => {
    if (networkCarrierFilter === 'all') return networkEdgeSegments;
    const edgesById = new Map((carrierSourceEdges ?? []).map(edge => [edge.id, edge]));
    const filtered: Record<number, number[]> = {};
    for (const [networkEdgeIdStr, segments] of Object.entries(networkEdgeSegments)) {
        const networkEdgeId = Number(networkEdgeIdStr);
        const epar = edgesById.get(networkEdgeId)?.epar;
        if (!epar) continue;
        if (networkCarrierFilter === 'elec' && epar.elec <= EPAR_EPSILON) continue;
        if (networkCarrierFilter === 'dh' && epar.dh <= EPAR_EPSILON) continue;
        filtered[networkEdgeId] = segments as number[];
    }
    return filtered;
}, [networkEdgeSegments, networkCarrierFilter, carrierSourceEdges]);

// only the street edges an actual network edge (CleanEdgeInput/CleanEdgeOutput) matching the
// active carrier filter runs along — house-provider connection edges are excluded for now
const networkStreetEdgeIds = useMemo(() => {
    const ids = new Set<number>();
    for (const segments of Object.values(filteredNetworkEdgeSegments) as number[][]) {
        for (const streetEdgeId of segments) ids.add(streetEdgeId);
    }
    return ids;
}, [filteredNetworkEdgeSegments]);

// street edges genuinely carrying built capacity (epar.elec > 0 / epar.dh > 0, matching the
// active carrier filter) — unlike networkStreetEdgeIds above, this always checks epar, even for
// 'all' (where filteredNetworkEdgeSegments skips the check and keeps every candidate edge for
// display). Used to find where a house connection actually taps into the built network, so an
// unbuilt candidate segment can't be mistaken for a tap point.
const activeNetworkStreetEdgeIds = useMemo(() => {
    const edgesById = new Map((carrierSourceEdges ?? []).map(edge => [edge.id, edge]));
    const ids = new Set<number>();
    for (const [networkEdgeIdStr, segments] of Object.entries(networkEdgeSegments)) {
        const epar = edgesById.get(Number(networkEdgeIdStr))?.epar;
        if (!epar) continue;
        if (networkCarrierFilter === 'elec' && epar.elec <= EPAR_EPSILON) continue;
        if (networkCarrierFilter === 'dh' && epar.dh <= EPAR_EPSILON) continue;
        if (networkCarrierFilter === 'all' && epar.elec <= EPAR_EPSILON && epar.dh <= EPAR_EPSILON) continue;
        for (const streetEdgeId of segments as number[]) ids.add(streetEdgeId);
    }
    return ids;
}, [networkEdgeSegments, networkCarrierFilter, carrierSourceEdges]);

// street edge id -> every street edge id sharing a network edge (CleanEdgeInput/
// CleanEdgeOutput) with it — so hovering/selecting one segment can highlight the whole
// physical run of cable/pipe, even where several network edges share a street edge
const streetEdgeToLinkedSegments: LinkLookup = useMemo(() => {
    const linked = new Map<number, Set<number>>();
    for (const segments of Object.values(filteredNetworkEdgeSegments) as number[][]) {
        const uniqueSegments = [...new Set(segments)];
        for (const streetEdgeId of uniqueSegments) {
            const set = linked.get(streetEdgeId) ?? new Set<number>();
            for (const other of uniqueSegments) set.add(other);
            linked.set(streetEdgeId, set);
        }
    }
    const lookup: LinkLookup = {};
    for (const [streetEdgeId, ids] of linked) {
        lookup[String(streetEdgeId)] = [...ids].map(String);
    }
    return lookup;
}, [filteredNetworkEdgeSegments]);

useEffect(() => {
    registerLookup('streetEdgeToLinkedSegments', streetEdgeToLinkedSegments);
}, [registerLookup, streetEdgeToLinkedSegments]);

// street edge id -> every network edge (CleanEdgeInput/CleanEdgeOutput) id running along it,
// matching the active carrier filter — several can share one street segment, hence a list
const streetEdgeToNetworkEdgeIds = useMemo(() => {
    const map = new Map<number, number[]>();
    for (const [networkEdgeIdStr, segments] of Object.entries(filteredNetworkEdgeSegments)) {
        const networkEdgeId = Number(networkEdgeIdStr);
        for (const streetEdgeId of new Set(segments as number[])) {
            const list = map.get(streetEdgeId) ?? [];
            list.push(networkEdgeId);
            map.set(streetEdgeId, list);
        }
    }
    return map;
}, [filteredNetworkEdgeSegments]);

// street edge id -> total parallel cables ('elec')/pipes ('dh') running along it, summed
// across every network edge sharing that segment (two network edges on one segment just add
// their counts) — only meaningful for a single-carrier filter, 'all' mixes both units together
const streetEdgeToParallelCount = useMemo(() => {
    if (networkCarrierFilter === 'all') return undefined;
    const edgesById = new Map((carrierSourceEdges ?? []).map(edge => [edge.id, edge]));
    const counts = new Map<number, number>();
    for (const [streetEdgeId, networkEdgeIds] of streetEdgeToNetworkEdgeIds) {
        let total = 0;
        for (const networkEdgeId of networkEdgeIds) {
            const epar = edgesById.get(networkEdgeId)?.epar;
            if (!epar) continue;
            total += networkCarrierFilter === 'elec' ? epar.elec : epar.dh;
        }
        counts.set(streetEdgeId, total);
    }
    return counts;
}, [networkCarrierFilter, carrierSourceEdges, streetEdgeToNetworkEdgeIds]);

const selectedEdgeId = [...(selections.get(edgeLayerId) ?? [])][0];

const selectedEdgeWorldCoord: Coord | undefined = useMemo(() => {
    if (!selectedEdgeId) return undefined;
    const edge = streetEdges[selectedEdgeId];
    if (!edge) return undefined;
    const [coordA, coordB] = edge.node_ids.map((nodeId: number) => streetNodes[nodeId]?.coord);
    if (!coordA || !coordB) return undefined;
    return [(coordA[0] + coordB[0]) / 2, (coordA[1] + coordB[1]) / 2];
}, [selectedEdgeId, streetEdges, streetNodes]);

// per network edge on the segment; costs only exist once solved, epar falls back to baseNetwork
const selectedEdgePopup = useMemo(() => {
    if (!selectedEdgeId) return undefined;
    const networkEdgeIds = streetEdgeToNetworkEdgeIds.get(Number(selectedEdgeId)) ?? [];
    if (networkEdgeIds.length === 0) return undefined;

    const outputEdgeById = (currNetworkData && !showBaseNetwork)
        ? new Map((currNetworkData as CleanNetworkOutput).edges.map(e => [e.id, e]))
        : undefined;

    const sections: TooltipContent[] = networkEdgeIds.map((networkEdgeId: number) => {
        const lines: BaseDisplayText[] = [];
        const inputEdge = baseNetwork?.edges.find((e: CleanEdgeInput) => e.id === networkEdgeId);
        if (inputEdge) {
            lines.push({
                label: t(tl.scenario.tooltip_edge_length),
                value: `${numberFormatHelper(inputEdge.length_km, 2)} ${t(tl.units.km)}`
            });
        }
        const outputEdge: CleanEdgeOutput | undefined = outputEdgeById?.get(networkEdgeId);
        if (outputEdge) {
            const format = (v: number) => numberFormatHelper(v, 4);
            lines.push({
                label: t(tl.scenario.tooltip_edge_epar_elec),
                value: `${numberFormatHelper(outputEdge.epar.elec, 0)} ${t(tl.units.pieces)}`
            });
            lines.push({
                label: t(tl.scenario.tooltip_edge_epar_dh),
                value: `${numberFormatHelper(outputEdge.epar.dh, 0)} ${t(tl.units.pieces)}`
            });
            lines.push({
                label: t(tl.scenario.scenario_cost_cable),
                value: `${numberFormatHelper(outputEdge.costs.cable, 2)} ${t(tl.units.m_euro_long)}`
            });
            lines.push({
                label: t(tl.scenario.scenario_cost_pipe),
                value: `${numberFormatHelper(outputEdge.costs.pipe, 2)} ${t(tl.units.m_euro_long)}`
            });
            pushField(lines, format, Math.abs(dhValueToNumber(outputEdge.q.h_supply)), t(tl.scenario.tooltip_edge_flow_supply), t(tl.units.cqm_s));
            if (useNonLinearModel && outputEdge.v) {
                pushField(lines, format, Math.abs(dhValueToNumber(outputEdge.v.h_supply)), t(tl.scenario.tooltip_edge_flow_velocity), t(tl.units.m_s));
            }
            if (useNonLinearModel && outputEdge.selected_dn_class) {
                lines.push({label: t(tl.scenario.tooltip_edge_dn_class), value: outputEdge.selected_dn_class});
            }
        } else if (inputEdge) {
            lines.push({
                label: t(tl.scenario.tooltip_edge_epar_elec),
                value: `${numberFormatHelper(inputEdge.epar.elec, 0)} ${t(tl.units.pieces)}`
            });
            lines.push({
                label: t(tl.scenario.tooltip_edge_epar_dh),
                value: `${numberFormatHelper(inputEdge.epar.dh, 0)} ${t(tl.units.pieces)}`
            });
        }
        return {
            title: `${t(tl.scenario.tooltip_edge_title)} ${networkEdgeId}`,
            lines,
        };
    });

    return {
        content: {
            title: `${t(tl.scenario.tooltip_edge_title)} ${networkEdgeIds.join(', ')}`,
            lines: [],
        } satisfies TooltipContent,
        measures: sections,
    };
}, [selectedEdgeId, streetEdgeToNetworkEdgeIds, baseNetwork, currNetworkData, showBaseNetwork, useNonLinearModel, numberFormatHelper, t, tl]);

const selectedEdgePopupContent = selectedEdgePopup?.content;
const selectedEdgeMeasures = selectedEdgePopup?.measures;

const closeSelectedEdgePopup = useCallback(() => {
    updateSelectionForLayer(edgeLayerId, [], 'replace');
}, [updateSelectionForLayer]);

// once filtered down to a single carrier, every remaining edge belongs to that carrier — so
// the whole layer can just be tinted with that carrier's color, same coding as the heating-
// tech icons (heat pump = electricity, district heating = dh)
const networkEdgeColor = useMemo(() => {
    if (networkCarrierFilter === 'elec') return setOpacity(HexToRGBColors(HP_COLOR_HEX), 200);
    if (networkCarrierFilter === 'dh') return setOpacity(HexToRGBColors(DH_COLOR_HEX), 200);
    return undefined;
}, [networkCarrierFilter]);

// street edge -> every owning cluster, across every cluster (not just the active one) —
// carrier-filtered like networkStreetEdgeIds above, and cut at the tap point into the actually
// built network (activeNetworkStreetEdgeIds, getVisibleHcPath) instead of excluding whole
// streets wholesale. Global so a clicked segment's popup keeps resolving even after hover moves
// to a different (or no) cluster.
// a Set, not a single id: two clusters' hc paths often share segments near the provider
// (before diverging to their own "last mile"), so one street edge can belong to several
// clusters at once — a single-value map would let the last cluster processed silently steal
// the segment from every earlier one.
const hcStreetEdgeToClusterId = useMemo(() => {
    const map = new Map<number, Set<string>>();
    for (const edge of carrierSourceEdges ?? []) {
        if (edge.cluster_id === undefined) continue;
        if (networkCarrierFilter === 'elec' && edge.epar.elec <= EPAR_EPSILON) continue;
        if (networkCarrierFilter === 'dh' && edge.epar.dh <= EPAR_EPSILON) continue;
        if (networkCarrierFilter === 'all' && edge.epar.elec <= EPAR_EPSILON && edge.epar.dh <= EPAR_EPSILON) continue;
        const buildingPaths: Record<number, number[]> = houseConnectionSegments[edge.id] ?? {};
        for (const path of Object.values(buildingPaths)) {
            for (const streetEdgeId of getVisibleHcPath(path, activeNetworkStreetEdgeIds)) {
                const clusters = map.get(streetEdgeId) ?? new Set<string>();
                clusters.add(String(edge.cluster_id));
                map.set(streetEdgeId, clusters);
            }
        }
    }
    return map;
}, [carrierSourceEdges, networkCarrierFilter, houseConnectionSegments, activeNetworkStreetEdgeIds]);

const selectedHcStreetEdgeId = [...(selections.get(clusterHouseConnectionLayerId) ?? [])][0];

// the single cluster whose house-connection segments should be drawn — same hover-takes-
// precedence-over-selection pattern as hoveredBuildingId/selectedBuildingId above. Both
// highlights/selections for overviewLayerId only ever hold at most one cluster id in practice
// (see InterLinkContextManager.tsx: a cluster hover/click always sets/replaces a single id).
// Falls back to the selected house-connection segment's owning cluster: clicking a hc segment
// clears every OTHER layer's selection (onClickId's global clearSelection()), including the
// cluster's own — without this fallback, activeClusterId would go undefined right as the hc
// segment gets selected, making the just-selected line (and its popup anchor) vanish instantly.
const hoveredClusterId = [...(highlights.get(overviewLayerId) ?? [])][0];
const selectedOverviewClusterId = [...(selections.get(overviewLayerId) ?? [])][0];
// bootstrap fallback only — picks an arbitrary owning cluster just to keep activeClusterId
// defined right as an hc segment gets selected (see comment above). Once that selection lands,
// CLICK_LINK_RULES has already (re-)selected the correct cluster on overviewLayerId directly,
// so selectedOverviewClusterId takes over and this arbitrary pick stops mattering.
const selectedHcClusterId = selectedHcStreetEdgeId
    ? [...(hcStreetEdgeToClusterId.get(Number(selectedHcStreetEdgeId)) ?? [])][0]
    : undefined;
const activeClusterId = hoveredClusterId ?? selectedOverviewClusterId ?? selectedHcClusterId;

// the active cluster's house-connection segment widths — hidden unless the network toggle is
// on, cleared while layerNetworkData is unavailable (scenario switch/loading), same reasoning
// as providerNodeLayer/buildingNodeLayer/networkEdgeLayer going empty during that gap.
// widths aren't backend-provided anymore: each building's path is cut at its tap point
// (getVisibleHcPath) and the remaining "last mile" segments of every building in the cluster
// are overlaid, counting how many buildings share each street edge.
const activeClusterHouseSegments = useMemo(() => {
    if (!activeClusterId || !effectiveShowFullNetwork || !layerNetworkData) return undefined;
    const hcEdge = (carrierSourceEdges ?? []).find(edge => {
        if (edge.cluster_id === undefined || String(edge.cluster_id) !== activeClusterId) return false;
        if (networkCarrierFilter === 'elec' && edge.epar.elec <= EPAR_EPSILON) return false;
        if (networkCarrierFilter === 'dh' && edge.epar.dh <= EPAR_EPSILON) return false;
        if (networkCarrierFilter === 'all' && edge.epar.elec <= EPAR_EPSILON && edge.epar.dh <= EPAR_EPSILON) return false;
        return true;
    });
    if (!hcEdge) return {};

    const buildingPaths: Record<number, number[]> = houseConnectionSegments[hcEdge.id] ?? {};
    const counts: Record<number, number> = {};
    for (const path of Object.values(buildingPaths)) {
        for (const streetEdgeId of getVisibleHcPath(path, activeNetworkStreetEdgeIds)) {
            counts[streetEdgeId] = (counts[streetEdgeId] ?? 0) + 1;
        }
    }
    return counts;
}, [activeClusterId, effectiveShowFullNetwork, layerNetworkData, carrierSourceEdges, networkCarrierFilter, houseConnectionSegments, activeNetworkStreetEdgeIds]);

// ids of the active cluster's own hc segments — the only ones actually rendered/clickable at
// any given moment, since the layer only ever draws one cluster's path (activeClusterId) at a
// time. hover/click propagation below is scoped to these instead of the raw global membership
// map, so a segment shared with another (currently invisible) cluster doesn't drag that other
// cluster along too.
const activeClusterHcStreetEdgeIds = useMemo(() => {
    return activeClusterHouseSegments ? Object.keys(activeClusterHouseSegments) : [];
}, [activeClusterHouseSegments]);

// hovering one of the active cluster's hc segments highlights the whole run — same mechanism
// as streetEdgeToLinkedSegments for network edges (see InterLinkContextManager.tsx)
const hcStreetEdgeToLinkedSegments: LinkLookup = useMemo(() => {
    const lookup: LinkLookup = {};
    for (const id of activeClusterHcStreetEdgeIds) lookup[id] = activeClusterHcStreetEdgeIds;
    return lookup;
}, [activeClusterHcStreetEdgeIds]);

useEffect(() => {
    registerLookup('hcStreetEdgeToLinkedSegments', hcStreetEdgeToLinkedSegments);
}, [registerLookup, hcStreetEdgeToLinkedSegments]);

// lets clicking a house-connection segment also (re-)select its owning cluster
// (overviewLayerId), see InterLinkContextManager.tsx's CLICK_LINK_RULES — always activeClusterId,
// since that's the cluster whose segment was actually visible and clicked
const hcStreetEdgeToClusterLookup: LinkLookup = useMemo(() => {
    const lookup: LinkLookup = {};
    if (!activeClusterId) return lookup;
    for (const id of activeClusterHcStreetEdgeIds) lookup[id] = [activeClusterId];
    return lookup;
}, [activeClusterHcStreetEdgeIds, activeClusterId]);

useEffect(() => {
    registerLookup('hcStreetEdgeToClusterId', hcStreetEdgeToClusterLookup);
}, [registerLookup, hcStreetEdgeToClusterLookup]);

const clusterHouseConnectionLayer = useMemo(() => {
    return getClusterHouseConnectionLayer(
        streetNodes,
        streetEdges,
        activeClusterId !== undefined ? Number(activeClusterId) : undefined,
        activeClusterHouseSegments,
        networkEdgeColor,
        isHighlighted,
        triggerKeyFor(clusterHouseConnectionLayerId),
        onHoverId,
        onClickId,
    )
}, [streetNodes, streetEdges, activeClusterId, activeClusterHouseSegments, networkEdgeColor, isHighlighted, triggerKeyFor, onHoverId, onClickId]);

// hover tooltip per street segment — just the owning cluster id, same "details live in the
// click popup instead" convention as the network edge tooltip above
useEffect(() => {
    const lookup: TooltipLookup = {};
    if (activeClusterId) {
        for (const id of activeClusterHcStreetEdgeIds) {
            lookup[id] = {
                lines: [{label: t(tl.scenario.tooltip_house_connection_title), value: activeClusterId}],
            };
        }
    }
    registerTooltipLookup(clusterHouseConnectionLayerId, lookup);
}, [registerTooltipLookup, activeClusterHcStreetEdgeIds, activeClusterId, t, tl]);

const selectedHcClusterWorldCoord: Coord | undefined = useMemo(() => {
    if (!selectedHcStreetEdgeId) return undefined;
    const edge = streetEdges[selectedHcStreetEdgeId];
    if (!edge) return undefined;
    const [coordA, coordB] = edge.node_ids.map((nodeId: number) => streetNodes[nodeId]?.coord);
    if (!coordA || !coordB) return undefined;
    return [(coordA[0] + coordB[0]) / 2, (coordA[1] + coordB[1]) / 2];
}, [selectedHcStreetEdgeId, streetEdges, streetNodes]);

const selectedHcClusterPopupContent: TooltipContent | undefined = useMemo(() => {
    if (!selectedHcStreetEdgeId) return undefined;
    // prefer the cluster actually selected on overviewLayerId (kept in sync by
    // CLICK_LINK_RULES) — a shared segment can belong to several clusters, so falling back to
    // an arbitrary member of hcStreetEdgeToClusterId's Set could show the wrong one's info
    const clusterId = selectedOverviewClusterId ?? selectedHcClusterId;
    if (!clusterId) return undefined;

    const lines: BaseDisplayText[] = [];

    const inputEdge = baseNetwork?.edges.find((e: CleanEdgeInput) => e.cluster_id !== undefined && String(e.cluster_id) === clusterId);
    if (inputEdge) {
        lines.push({
            label: t(tl.scenario.tooltip_hc_avg_length),
            value: `${numberFormatHelper(inputEdge.length_km, 2)} ${t(tl.units.km)}`
        });
    }

    const clusterInput = baseNetwork?.clusters.find((c: CleanClusterInput) => String(c.id) === clusterId);
    if (clusterInput) {
        lines.push({
            label: t(tl.scenario.baseline_consumers),
            value: `${numberFormatHelper(clusterInput.consumers_per_cluster, 0)}`
        });
    }

    if (currNetworkData && !showBaseNetwork) {
        const outputEdge = (currNetworkData as CleanNetworkOutput).edges.find(e => e.cluster_id !== undefined && String(e.cluster_id) === clusterId);
        if (outputEdge) {
            lines.push({
                label: t(tl.scenario.tooltip_edge_epar_elec),
                value: `${numberFormatHelper(outputEdge.epar.elec, 0)} ${t(tl.units.pieces)}`
            });
            lines.push({
                label: t(tl.scenario.tooltip_edge_epar_dh),
                value: `${numberFormatHelper(outputEdge.epar.dh, 0)} ${t(tl.units.pieces)}`
            });
        }
        const clusterOutput = (currNetworkData as CleanNetworkOutput).clusters.find(c => String(c.id) === clusterId);
        if (clusterOutput) {
            lines.push({
                label: t(tl.scenario.scenario_cost_cable_hc),
                value: `${numberFormatHelper(clusterOutput.costs.cable_hc, 2)} ${t(tl.units.m_euro_long)}`
            });
            lines.push({
                label: t(tl.scenario.scenario_cost_dh),
                value: `${numberFormatHelper(clusterOutput.costs.dh_connect, 2)} ${t(tl.units.m_euro_long)}`
            });
        }
    }

    return {
        title: `${t(tl.scenario.tooltip_house_connection_title)} ${clusterId}`,
        lines,
    };
}, [selectedHcStreetEdgeId, selectedOverviewClusterId, selectedHcClusterId, baseNetwork, currNetworkData, showBaseNetwork, numberFormatHelper, t, tl]);

const closeSelectedHcClusterPopup = useCallback(() => {
    updateSelectionForLayer(clusterHouseConnectionLayerId, [], 'replace');
}, [updateSelectionForLayer]);

// building connection points (building_to_street_node) for the active (hovered/selected)
// cluster only — shown together with its house-connection segments, not for every building
// the instant the network toggle is switched on
const activeClusterBuildingNodeIds = useMemo(() => {
    if (!activeClusterId || !effectiveShowFullNetwork || !clusterToBuildings) return undefined;
    const buildingIds = clusterToBuildings[activeClusterId] ?? [];
    const ids = new Set<number>();
    for (const buildingId of buildingIds) {
        const streetNodeId = buildingToStreetNodeLookup[Number(buildingId)];
        if (streetNodeId !== undefined) ids.add(streetNodeId);
    }
    return ids;
}, [activeClusterId, effectiveShowFullNetwork, clusterToBuildings, buildingToStreetNodeLookup]);

const [providerNodeLayer, buildingNodeLayer, networkEdgeLayer] = useMemo(() => {
    if (!clusterToMergedBuilding) return [undefined, undefined, undefined];

    return getNetworkOverviewLayers(
        streetNodes,
        streetEdges,
        buildingToStreetNodeLookup,
        providerToStreetNodeLookup,
        injectionNodeIds,
        effectiveShowFullNetwork,
        isHighlighted,
        triggerKeyFor,
        onHoverId,
        onClickId,
        rejectedDhNodeIds,
        networkStreetEdgeIds,
        networkEdgeColor,
        streetEdgeToParallelCount,
        activeClusterBuildingNodeIds,
    )


}, [clusterToMergedBuilding, streetNodes, streetEdges, buildingToStreetNodeLookup, providerToStreetNodeLookup, injectionNodeIds, effectiveShowFullNetwork, isHighlighted, triggerKeyFor, onHoverId, onClickId, rejectedDhNodeIds, networkStreetEdgeIds, networkEdgeColor, streetEdgeToParallelCount, activeClusterBuildingNodeIds]);

useEffect(() => {

    if (!clusterToMergedBuilding) return

    // layerNetworkData (not currNetworkData) so cluster hover tooltips still work while
    // previewing "Individuell" before its first solve
    if (!layerNetworkData) return
    const clusterInfoLookup: TooltipLookup = {}

    for (const cluster of layerNetworkData.clusters) {
        //for (const [clusterId, mergedBuildingIds] of Object.entries(clusterToMergedBuildingMap)) {
        const clusterId: string = String(cluster.id)
        if (!Object.hasOwn(clusterToMergedBuilding, clusterId)) {
            continue;
        }
        const mergedBuildingIds: string[] = clusterToMergedBuilding[cluster.id]

        clusterInfoLookup[clusterId] = {
            title: `${t(tl.scenario.cluster_info_title)} ${clusterId}`,
            lines: [
                {
                    label: t(tl.scenario.tooltip_building_count),
                    value: String(mergedBuildingIds.reduce((acc, id) => {
                        return acc + mergedBuildingLookup[id].ids_merged.length
                    }, 0))
                },
            ]
        }
    }

    registerTooltipLookup(overviewLayerId, clusterInfoLookup);
}, [registerTooltipLookup, clusterToMergedBuilding, layerNetworkData]);


useEffect(() => {
    if (!isReady) return

    const genericNodeTooltipLookup: TooltipLookup = {}
    const providerNodeTooltipLookup: TooltipLookup = {}
    for (const node of Object.values(streetNodes)) {
        // MapTooltip only renders when `lines` is non-empty, so the id goes there
        // rather than into `title` alone
        genericNodeTooltipLookup[String(node.node_id)] = {
            lines: [
                {label: t(tl.scenario.street_node_title), value: String(node.node_id)},
            ],
        }

        // provider nodes only get the title (injection point vs. distribution node) — all
        // details live in the click popup (see selectedNodePopupContent above). MapTooltip
        // only renders when `lines` is non-empty, so the title text goes there as the sole line
        const provider = tooltipProviderLookup[node.node_id]
        if (provider) {
            const isDistributionNode = !providerSourceById[provider.id];
            const titleLabel = isDistributionNode ? t(tl.scenario.tooltip_distribution_point_title) : t(tl.scenario.tooltip_injection_point_title);
            providerNodeTooltipLookup[String(node.node_id)] = {
                lines: [
                    {label: titleLabel, value: String(provider.id)},
                ],
            }
        } else {
            providerNodeTooltipLookup[String(node.node_id)] = genericNodeTooltipLookup[String(node.node_id)]
        }
    }

    registerTooltipLookup(nodeLayerId, providerNodeTooltipLookup);
    registerTooltipLookup(buildingNodeLayerId, genericNodeTooltipLookup);
}, [registerTooltipLookup, streetNodes, tooltipProviderLookup, providerSourceById, isReady, t, tl]);

// hover tooltip for street segments — just the network edge id(s) running along it, no
// details (those show up in the click popup instead, see selectedEdgePopup above)
useEffect(() => {
    if (!isReady) return

    const edgeTooltipLookup: TooltipLookup = {}
    for (const [streetEdgeId, networkEdgeIds] of streetEdgeToNetworkEdgeIds) {
        edgeTooltipLookup[String(streetEdgeId)] = {
            lines: [
                {label: t(tl.scenario.tooltip_edge_title), value: networkEdgeIds.join(', ')},
            ],
        }
    }

    registerTooltipLookup(edgeLayerId, edgeTooltipLookup);
}, [registerTooltipLookup, streetEdgeToNetworkEdgeIds, isReady, t, tl]);


* */