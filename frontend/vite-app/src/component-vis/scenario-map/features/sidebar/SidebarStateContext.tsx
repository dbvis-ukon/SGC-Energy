import React, {createContext, useCallback, useContext, useEffect, useMemo, useRef, useState} from "react";
import {Grid} from "antd";
import {useScopeState} from "../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {SCOPE_DEPTH, ScopeLevel} from "../../../../global-data-handler/semantic-scope/scope-levels.ts";


interface SidebarState {
    sidebarCollapsed: boolean;
    setSidebarCollapsed: (collapsed: boolean) => void;
    /** e.g. tapping a quarter on the map, like tapping a place in google maps */
    openSidebar: () => void;
    /** narrow screens, where the open sidebar covers the whole map */
    sidebarCoversMap: boolean;
    /** drilled in (cluster, building) while collapsed: the collapsed sidebar shows a blinking hint */
    showDrillHint: boolean;
    /** the sidebar was opened from the hint, it should scroll to the result tabs once; call to consume */
    consumeResultScroll: () => boolean;
}

const SidebarStateContext = createContext<SidebarState | undefined>(undefined);


/** Collapsed state of the scenario map sidebar. Open by default on wide screens, collapsed on phones
 *  (the open sidebar covers the whole map there), after the first toggle the user's choice wins. */
export const SidebarStateProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const screens = Grid.useBreakpoint();
    const sidebarCoversMap = !screens.md;
    const [userCollapsed, setUserCollapsed] = useState<boolean>();
    const sidebarCollapsed = userCollapsed ?? sidebarCoversMap;

    // no auto open when drilling in (disorienting), only a hint on the collapsed sidebar
    const {scope} = useScopeState();
    const depth = SCOPE_DEPTH[scope.level];
    // which cluster/building is selected, so switching to another one at the same level counts as well
    const selectionKey = "clusterId" in scope ? `${scope.clusterId}/${"buildingId" in scope ? scope.buildingId : ""}` : "";
    const prevRef = useRef({depth, selectionKey});
    const [showDrillHint, setShowDrillHint] = useState(false);
    useEffect(() => {
        const prev = prevRef.current;
        prevRef.current = {depth, selectionKey};
        // only within a quarter: entering one comes from the sidebar's own button
        const drilledIn = depth > prev.depth && prev.depth >= SCOPE_DEPTH[ScopeLevel.ClusterOverview];
        // another cluster or building at the same level, e.g. tapping the neighbour on the map
        const switched = depth === prev.depth && depth > SCOPE_DEPTH[ScopeLevel.ClusterOverview] && selectionKey !== prev.selectionKey;
        if ((drilledIn || switched) && sidebarCollapsed) setShowDrillHint(true);
        else if (depth < SCOPE_DEPTH[ScopeLevel.ClusterOverview]) setShowDrillHint(false); // back in the quarter overview
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [depth, selectionKey]);

    const resultScrollRef = useRef(false);
    const setSidebarCollapsed = useCallback((collapsed: boolean) => {
        setUserCollapsed(collapsed);
        if (!collapsed) {
            setShowDrillHint(hint => {
                if (hint) resultScrollRef.current = true;
                return false;
            });
        }
    }, []);
    const openSidebar = useCallback(() => setSidebarCollapsed(false), [setSidebarCollapsed]);
    const consumeResultScroll = useCallback(() => {
        const pending = resultScrollRef.current;
        resultScrollRef.current = false;
        return pending;
    }, []);

    const value = useMemo(() => ({
        sidebarCollapsed,
        setSidebarCollapsed,
        openSidebar,
        sidebarCoversMap,
        showDrillHint: showDrillHint && sidebarCollapsed,
        consumeResultScroll,
    }), [sidebarCollapsed, setSidebarCollapsed, openSidebar, sidebarCoversMap, showDrillHint, consumeResultScroll]);

    return <SidebarStateContext.Provider value={value}>{children}</SidebarStateContext.Provider>;
};

// eslint-disable-next-line react-refresh/only-export-components
export const useSidebarState = (): SidebarState => {
    const ctx = useContext(SidebarStateContext);
    if (!ctx) throw new Error("useSidebarState must be used within SidebarStateProvider");
    return ctx;
};
