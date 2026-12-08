import {Color, Layer} from "@deck.gl/core";
import {useMapThemeContext} from "../../contexts/interaction/theme-context/MapThemeContextManager.tsx";
import {useMemo} from "react";
import {getTileLayer} from "../layer-factory/tile-layer.ts";
import {MapThemeType} from "../../contexts/interaction/theme-context/map-theme-helper.ts";
import {TileTintExtension, TintOpts} from "../style-helper/layer-extensions/tint-extensions.ts";
import {
    MAP_BLUEPRINT_TINT_GROUND_RGB,
    MAP_BLUEPRINT_TINT_STREETS_RGB,
    MAP_DEFAULT_TINT_GROUND_RGB,
    MAP_DEFAULT_TINT_STREETS_RGB,
    MAP_INPUT_TINT_GROUND_RGB,
    MAP_INPUT_TINT_STREETS_RGB
} from "../../../helper/color-helper.ts";


// CARTO basemap tiles without an API key. Fine for local use and light traffic; under heavier load CARTO may answer
// with "API key necessary". For a public deployment, use your own CARTO key (append `?key=<your key>`) or your own
// tile provider, and keep the attribution in MapAttribution.tsx visible.
const BASEMAP_URL = 'https://cartodb-basemaps-a.global.ssl.fastly.net/dark_nolabels/{z}/{x}/{y}.png';


const rgb3 = (c: Color): [number, number, number] => [c[0], c[1], c[2]];

const THEME_TINTS = {
    [MapThemeType.scenario]: {
        ground: rgb3(MAP_DEFAULT_TINT_GROUND_RGB),
        line: rgb3(MAP_DEFAULT_TINT_STREETS_RGB),
        lo: 0.01,
        hi: 0.85,
        gamma: 0.6,
    },
    [MapThemeType.input]: {
        ground: rgb3(MAP_INPUT_TINT_GROUND_RGB),
        line: rgb3(MAP_INPUT_TINT_STREETS_RGB),
        lo: 0.15,
        hi: 0.75,
        gamma: 0.6,
    },
    [MapThemeType.blueprint]: {
        ground: rgb3(MAP_BLUEPRINT_TINT_GROUND_RGB),
        line: rgb3(MAP_BLUEPRINT_TINT_STREETS_RGB),
        lo: 0.01,
        hi: 0.50,
        gamma: 0.5,
    },
} as const satisfies Record<MapThemeType, Required<TintOpts>>;

const TINTS = Object.fromEntries(
    Object.values(MapThemeType).map(theme => [
        theme,
        new TileTintExtension(THEME_TINTS[theme]),
    ]),
) as Record<MapThemeType, TileTintExtension>;


export function useBaseTileLayerBuilder(): Layer | null {

    const {mapTheme} = useMapThemeContext()

    return useMemo(() => {
        return getTileLayer({
            layerId: `base-tile-map-${mapTheme}`,
            baseUrl: BASEMAP_URL,
            extensions: [TINTS[mapTheme]],
        });
    }, [mapTheme]);
}