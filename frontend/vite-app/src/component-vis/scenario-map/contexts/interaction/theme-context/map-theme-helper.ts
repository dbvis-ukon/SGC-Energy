export const MapThemeType = {
    scenario: 'scenario',       // default
    input: 'input',
    blueprint: 'blueprint',     // for edit mode
} as const;

export type MapThemeType = (typeof MapThemeType)[keyof typeof MapThemeType];