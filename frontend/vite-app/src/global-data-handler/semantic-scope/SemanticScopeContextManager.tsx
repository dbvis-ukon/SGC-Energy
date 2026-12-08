import React, {useCallback, useMemo, useState} from "react";
import {
    directionOf,
    DrillTo,
    ROOT_DEPTH,
    sameTrail,
    Scope,
    SCOPE_DEPTH,
    ScopeDirection,
    scopeFromDrillTrail
} from "./scope-levels.ts";


interface ScopeActionsContextProps {
    drillTo: DrillTo;
    scopeOut: (levels?: number) => void;
    reset: () => void;
}

interface ScopeStateContextProps {
    scope: Scope;
}


const ScopeActionsContext = React.createContext<ScopeActionsContextProps | undefined>(undefined);
const ScopeStateContext = React.createContext<ScopeStateContextProps | undefined>(undefined);

export const useScopeActions = () => {
    const context = React.useContext(ScopeActionsContext);
    if (!context) throw new Error('useScopeActions must be used within a SemanticScopeProvider');
    return context;
};

export const useScopeState = () => {
    const context = React.useContext(ScopeStateContext);
    if (!context) throw new Error('useScopeState must be used within a SemanticScopeProvider');
    return context;
};

const INITIAL_TRAIL: string[] = []; // start in the quarter overview, a quarter is entered from there

export const SemanticScopeProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const [{drillTrail, direction: _}, setState] = useState<{
        drillTrail: string[];
        direction: ScopeDirection;
    }>({drillTrail: INITIAL_TRAIL, direction: 'same'});

    /**
     * The only writer. `compute` returns the next trail, or null to reject the
     * transition. An unchanged trail returns the previous state object, so React
     * bails out and no layer downstream rebuilds.
     */
    const updateTrail = useCallback(
        (compute: (prev: readonly string[]) => string[] | null) => {
            setState(prev => {
                const next = compute(prev.drillTrail);
                if (!next || sameTrail(prev.drillTrail, next)) return prev;
                return {drillTrail: next, direction: directionOf(prev.drillTrail, next)};
            });
        },
        [],
    );

    /**
     * One id is the usual case (click a cluster from ClusterOverview); several let a
     * caller jump to a level it has no parent for yet:
     *   drillTo(SingleCluster, clusterId)
     *   drillTo(SingleBuilding, clusterId, buildingId)   // from ClusterOverview
     * Truncating to `keep` and appending covers drill-in, lateral swap and
     * re-selection with a single rule.
     */
    const drillTo = useCallback<DrillTo>(
        (level, ...tailIds) => {
            const targetDepth = SCOPE_DEPTH[level];
            const keep = targetDepth - tailIds.length; // ancestors taken from the current trail
            if (keep < 0) return;                      // more ids than this level has slots
            updateTrail(prev => (prev.length < keep ? null : [...prev.slice(0, keep), ...tailIds]));
        },
        [updateTrail],
    );

    const scopeOut = useCallback(
        (levels = 1) =>
            updateTrail(prev => prev.slice(0, Math.max(ROOT_DEPTH, prev.length - levels))),
        [updateTrail],
    );

    const reset = useCallback(() => updateTrail(prev => prev.slice(0, ROOT_DEPTH)), [updateTrail]);

    // Never invalidated: updateTrail has empty deps, so all three are stable forever.
    const actions = useMemo(() => ({drillTo, scopeOut, reset}), [drillTo, scopeOut, reset]);

    // Own memo so scope identity survives a direction-only change —
    // clusterIdOf(scope) feeds the style resolvers.
    const scope = useMemo(() => scopeFromDrillTrail(drillTrail), [drillTrail]);

    const state = useMemo(
        () => ({scope}),
        [scope],
    );

    return (
        <ScopeActionsContext.Provider value={actions}>
            <ScopeStateContext.Provider value={state}>
                {children}
            </ScopeStateContext.Provider>
        </ScopeActionsContext.Provider>
    );
};
