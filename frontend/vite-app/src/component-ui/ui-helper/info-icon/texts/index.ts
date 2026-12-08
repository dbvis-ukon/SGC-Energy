import {LocalizedExplainer} from "../explainer-types.ts";
import {generalExplainers} from "./general.tsx";
import {scenarioExplainers} from "./scenario.tsx";
import {retrofitExplainers} from "./retrofit.tsx";


// Keys must be unique across groups, a later spread silently wins
const allExplainers = {
    ...generalExplainers,
    ...scenarioExplainers,
    ...retrofitExplainers,
};

export type ExplainerKey = keyof typeof allExplainers;

export const explainers: Record<ExplainerKey, LocalizedExplainer> = allExplainers;
