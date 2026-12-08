import {
    AppliedInsulation,
    BaseEnvelopeResponse,
    InputHouseDataResponse,
    MeasureCatalogResponse,
    MeasureSpec,
    RetrofitDataResponse,
    RetrofitTransmission,
} from "../../api-handler/optimization-data-types.ts";

export type EnvelopeKey = keyof BaseEnvelopeResponse;

export interface PortraitElement {
    U: number;
    insulation: AppliedInsulation[];
    spec: MeasureSpec | null;       // replaced opening
    dExisting: number;              // existing insulation left in this state (m)
}

export type PortraitEnvelope = Record<EnvelopeKey, PortraitElement>;

export type PortraitState = "old" | "new";

// Envelope of one state: measures in effect per element and U from opt, else the house's own U.
export const buildPortraitEnvelope = (
    house: InputHouseDataResponse,
    measures: RetrofitDataResponse | undefined,
    transmission: RetrofitTransmission | undefined,
    state: PortraitState,
    catalog?: MeasureCatalogResponse,
): PortraitEnvelope => {
    const keys = Object.keys(house.envl) as EnvelopeKey[];
    return Object.fromEntries(keys.map((key) => {
        // old = pre_applied, new = pre_applied plus to_apply, as in opt
        const applied = !!measures
            && (measures.pre_applied.envl[key] || (state === "new" && measures.to_apply.envl[key]));
        const measure = measures?.envl[key];
        const insulation = applied ? measure?.insulation ?? [] : [];
        const replaced = insulation.some((m) => catalog?.[key]?.[m.spec]?.replace);
        return [key, {
            U: transmission?.[state].envl[key]?.U ?? house.envl[key].U,            insulation,
            spec: applied ? measure?.spec ?? null : null,
            dExisting: replaced ? 0 : house.envl[key].d_existing ?? 0,
        }];
    })) as PortraitEnvelope;
};
