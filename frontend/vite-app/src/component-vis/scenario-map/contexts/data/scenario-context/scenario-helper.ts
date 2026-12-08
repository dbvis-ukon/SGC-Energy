import {ScenarioOption, ScenarioStatus, ScenarioStore} from "./scenario-types.ts";

// This is the unified scenario handler context
export const createInitialScenarioStatus = (): Record<ScenarioOption, ScenarioStatus> =>
    Object.values(ScenarioOption).reduce(
        (acc, option) => {
            acc[option] = ScenarioStatus.absent;
            return acc;
        },
        {} as Record<ScenarioOption, ScenarioStatus>,
    );

export const emptyStore = (key: string): ScenarioStore => ({
    key,
    input: null,
    inputStatus: ScenarioStatus.pending,
    outputs: new Map(),
    outputStatus: new Map(),
});
