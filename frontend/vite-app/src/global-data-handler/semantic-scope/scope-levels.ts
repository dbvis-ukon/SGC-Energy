export const ScopeLevel = {
    // etc. multiple municipalities per Landkreis (County)
    // BoroughOverview: 'boroughOverview', // multiple boroughs per municipality   (Kommune)   // TODO
    QuarterOverview: 'quarterOverview', // multiple quarters per borough      (Stadtteil)
    ClusterOverview: 'clusterOverview', // multiple clusters in one quarter   (Quartier)
    SingleCluster: 'singleCluster',   // multiple buildings per cluster     (Gruppe)
    SingleBuilding: 'singleBuilding',  // just a single building             (Gebäude)
} as const;

export type ScopeLevel = (typeof ScopeLevel)[keyof typeof ScopeLevel];

/** Public, narrowable shape -> UI switches on `level` */
export type Scope =
    | { level: typeof ScopeLevel.QuarterOverview }
    | { level: typeof ScopeLevel.ClusterOverview; quarterId: string }
    | { level: typeof ScopeLevel.SingleCluster; quarterId: string; clusterId: string }
    | { level: typeof ScopeLevel.SingleBuilding; quarterId: string; clusterId: string; buildingId: string };

export type ScopeDirection = 'in' | 'out' | 'same';

/** Outermost first. This is the ONLY place the hierarchy is written down:
 * index === depth === number of ids needed to be at that level. Adding BoroughOverview later = unshift it here,
 * everything else follows.*/
export const LEVELS_BY_DEPTH = [
    ScopeLevel.QuarterOverview, // depth 0 — root, no ids, no DB calls
    ScopeLevel.ClusterOverview, // depth 1 — [quarterId]
    ScopeLevel.SingleCluster,   // depth 2 — [quarterId, clusterId]
    ScopeLevel.SingleBuilding,  // depth 3 — [quarterId, clusterId, buildingId]
] as const;

/** Record (not indexOf) so a level missing from LEVELS_BY_DEPTH fails to compile instead of silently ranking -1. */
export const SCOPE_DEPTH: Record<ScopeLevel, number> = Object.fromEntries(
    LEVELS_BY_DEPTH.map((l, i) => [l, i])
) as Record<ScopeLevel, number>;

/** Depth the trail returns to on reset: the quarter overview, where a quarter is picked. */
export const ROOT_DEPTH = SCOPE_DEPTH[ScopeLevel.QuarterOverview]; // 0

/** Levels at or deeper than L, derived from the tuple order. */
type LevelsFrom<T extends readonly ScopeLevel[], L extends ScopeLevel> =
    T extends readonly [infer Head, ...infer Tail]
        ? Head extends L
            ? T[number]                                              // L found — take the rest
            : Tail extends readonly ScopeLevel[] ? LevelsFrom<Tail, L> : never
        : never;

/** The Scope members that are at least as deep as L with their ids non-optional. */
export type ScopeAtLeast<L extends ScopeLevel> =
    Extract<Scope, { level: LevelsFrom<typeof LEVELS_BY_DEPTH, L> }>;

/** Scope to `level` by supplying its trailing ids, see drillTo updater in provider */
export type DrillTo = (level: ScopeLevel, ...tailIds: string[]) => void;


/** Pure functions outside context */
export const sameTrail = (a: readonly string[], b: readonly string[]) =>
    a.length === b.length && a.every((v, i) => v === b[i]);

export const directionOf = (prev: readonly string[], next: readonly string[]): ScopeDirection =>
    next.length > prev.length ? 'in' : next.length < prev.length ? 'out' : 'same';

export const scopeFromDrillTrail = (drillTrail: readonly string[]): Scope => {
    const [quarterId, clusterId, buildingId] = drillTrail;
    if (!quarterId) return {level: ScopeLevel.QuarterOverview};
    if (clusterId && buildingId) return {level: ScopeLevel.SingleBuilding, quarterId, clusterId, buildingId};
    if (clusterId) return {level: ScopeLevel.SingleCluster, quarterId, clusterId};
    return {level: ScopeLevel.ClusterOverview, quarterId};
};

export const isScopeAtLeast = <L extends ScopeLevel>(scope: Scope, level: L): scope is ScopeAtLeast<L> =>
    SCOPE_DEPTH[scope.level] >= SCOPE_DEPTH[level];

/** One level out, or null at the root (back button's functionality). */
export const parentLevelOf = (level: ScopeLevel): ScopeLevel | null => {
    const depth = SCOPE_DEPTH[level];
    return depth > ROOT_DEPTH ? LEVELS_BY_DEPTH[depth - 1] : null;
};

export const canDrillOut = (scope: Scope): boolean =>
    parentLevelOf(scope.level) !== null;


export const quarterIdOf = (scope: Scope): string | null =>
    isScopeAtLeast(scope, ScopeLevel.ClusterOverview) ? scope.quarterId : null;

export const clusterIdOf = (scope: Scope): string | null =>
    isScopeAtLeast(scope, ScopeLevel.SingleCluster) ? scope.clusterId : null;

export const buildingIdOf = (scope: Scope): string | null =>
    isScopeAtLeast(scope, ScopeLevel.SingleBuilding) ? scope.buildingId : null;



