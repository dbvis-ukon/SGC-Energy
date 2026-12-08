import {ScenarioNetworkInput, ScenarioNetworkOutput} from "../../../../../api-handler/optimization-data-types.ts";
import {TranslationPath} from "../../../../../translation-handler/translations.ts";


export type UnifiedScenarioNetworkType = ScenarioNetworkInput | ScenarioNetworkOutput;

export const ScenarioOption = {
    input: "input",     // a special flag as this is technically no "scenario", but managed as such for convenience
    optimal: "optimal", // these are now the real outputScenarios
    dh: "dh",
    hp: "hp",
    mixed: "mixed",
    custom: "custom",
} as const;

export type ScenarioOption = (typeof ScenarioOption)[keyof typeof ScenarioOption];

export const ScenarioStatus = {
    absent: "absent",
    pending: "pending",
    ready: "loaded",
    error: "error",
} as const;

export type ScenarioStatus = (typeof ScenarioStatus)[keyof typeof ScenarioStatus];

// We use the translationPaths that usually hide behind 'tl', as they are simple dot-separated strings
export const ScenarioOptionsNamingMap: Record<ScenarioOption, TranslationPath> = {
    [ScenarioOption.optimal]: "scenario.option_optimal",
    [ScenarioOption.hp]: "scenario.option_hp",
    [ScenarioOption.dh]: "scenario.option_dh",
    [ScenarioOption.mixed]: "scenario.option_mixed",
    [ScenarioOption.custom]: "scenario.option_custom",
    [ScenarioOption.input]: "scenario.option_base",
}

export const OUTPUT_OPTIONS: ReadonlySet<ScenarioOption> = new Set([
    ScenarioOption.optimal, ScenarioOption.dh, ScenarioOption.hp, ScenarioOption.mixed, ScenarioOption.custom,
]);

// Solved once by the backend pipeline with default params and stored in the DB; opt returns these without solving
export type PrecomputedScenarioOption =
    typeof ScenarioOption.optimal | typeof ScenarioOption.hp | typeof ScenarioOption.dh | typeof ScenarioOption.mixed;
export const PRECOMPUTED_OPTIONS: ReadonlySet<ScenarioOption> = new Set([
    ScenarioOption.optimal, ScenarioOption.hp, ScenarioOption.dh, ScenarioOption.mixed,
]);
export const isPrecomputedOption = (option: ScenarioOption): option is PrecomputedScenarioOption =>
    PRECOMPUTED_OPTIONS.has(option);

export const DEFAULT_SCENARIO_OPTION: ScenarioOption = ScenarioOption.optimal;
export const CLUSTER_SOURCE_OPTION: ScenarioOption = ScenarioOption.optimal;

export type OutputKey = string;                                  // `${option}@${paramsVersion}`
export const outputKeyFor = (option: ScenarioOption, v: number): OutputKey => `${option}@${v}`;

export type ScenarioStore = {
    key: string;                                          // quarterId
    input: ScenarioNetworkInput | null;
    inputStatus: ScenarioStatus;
    outputs: Map<OutputKey, ScenarioNetworkOutput>;
    outputStatus: Map<OutputKey, ScenarioStatus>;
};

