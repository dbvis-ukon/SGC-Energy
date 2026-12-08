import {tl, TranslationPath} from "../../../translation-handler/translations.ts";


/** Every component the WidgetFactory can render. The value is stored as the tab node's `component`. */
export const LayoutTab = {
    Home: 'home',
    ScenarioMap: 'map-scenario-vis',
    RetrofitCalculator: 'retrofit-calculator',
    Sources: 'sources',
    Imprint: 'imprint',
    PrivacyPolicy: 'privacy-policy',
    Debug: 'debug',   // dev only, not part of the initial layout
} as const;

export type LayoutTab = (typeof LayoutTab)[keyof typeof LayoutTab];


/** Tabs of the initial layout, in display order. Their node id equals their LayoutTab value,
 * so they can be addressed directly (see switchToTab). Titles are kept in sync with the locale by the LayoutProvider. */
export const INITIAL_TABS = [
    {tab: LayoutTab.Home, title: tl.homepage.title},
    {tab: LayoutTab.ScenarioMap, title: tl.scenario.title},
    {tab: LayoutTab.RetrofitCalculator, title: tl.retroFitSelector.short_title},
    {tab: LayoutTab.Sources, title: tl.sources.title},
    {tab: LayoutTab.Imprint, title: tl.imprint.short_title},
    {tab: LayoutTab.PrivacyPolicy, title: tl.privacy_policy.title},
] as const satisfies readonly { tab: LayoutTab; title: TranslationPath }[];
