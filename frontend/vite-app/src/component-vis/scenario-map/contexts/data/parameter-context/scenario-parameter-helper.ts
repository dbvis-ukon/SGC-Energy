import {InputUserNetwork, NetworkParams} from "../../../../../api-handler/optimization-data-types.ts";

// t starts undefined ("Optimal" — optimizer picks the mix freely); the retrofit bounds start
// with real values since that slider has no "optimal" mode and always shows some position.
// x_retro_lb=0/x_retro_ub=1 is the unconstrained default (same as the model's own [0,1] bounds).
export const DEFAULT_USER_INPUT: Readonly<InputUserNetwork> = {
    cluster: [],
    provider: [],
    t: undefined,
    x_retro_lb: 0,
    x_retro_ub: 1,
};

export type NetworkSectionKey = 'costs' | 'beta' | 'f_OM';
export type NetworkBaseKey = Exclude<keyof NetworkParams, NetworkSectionKey | 'dn_reference'>;

export const ToggleType = {
    saveSolution: "saveSolution",
    useNonLinearModel: "useNonLinearModel",
}

export type ToggleType = (typeof ToggleType)[keyof typeof ToggleType];

// top-level scalar NetworkParams fields exposed in the network parameter editor
export type NetworkPhysicalParamKey = 'pow_fac_e' | 'pow_fac_dh' | 'mu_e' | 'mu_dh' | 'cop' | 'cop_dh'
    | 'eta_pump' | 'delta_p_min' | 'T_max' | 'T_ret' | 'delta'


export type CustomEditing =
    | { active: false }
    | { active: true; startedFromVersion: number };

export const NOT_EDITING: CustomEditing = {active: false};