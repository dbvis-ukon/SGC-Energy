import type {Color, Material, Unit} from "@deck.gl/core";


/** Resolves a per-feature value, never returns undefined! */
export type Resolver<V> = (id: string) => V;

export type ColorForId = Resolver<Color>;
export type NumberForId = Resolver<number>;

export type ColorMap = Record<string, Color>;
export type ColorMapLookup = Record<string, ColorMap>

export type NumberMap = Record<string, number>;
export type NumberMapLookup = Record<string, NumberMap>;

/** explicitly encoding possible interaction levels to map from*/
export type InteractionLevel<T> = { base: T; hover?: T; selected?: T; inSelectedHover?: T };
export type ColorPerInteractionLevel = InteractionLevel<ColorForId>;
export type NumberPerInteractionLevel = InteractionLevel<NumberForId>;


/** Precedence: (inSelectedHover >) hover > selected > base. Optional slots fall through to base. */
export const pickInteractionLevel = <V>(
    level: InteractionLevel<Resolver<V>>,
    hoveredIdSet: ReadonlySet<string>,
    selectedIdSet: ReadonlySet<string>,
): Resolver<V> => (id: string): V =>
    level.inSelectedHover && hoveredIdSet.has(id) && selectedIdSet.has(id) ? level.inSelectedHover(id) :
        level.hover && hoveredIdSet.has(id) ? level.hover(id)
            : level.selected && selectedIdSet.has(id) ? level.selected(id)
                : level.base(id);


export type PolygonFlags = {
    filled: boolean;
    stroked: boolean;
    extruded: boolean;
    wireframe: boolean;
    depthWrite: boolean;
    material: Material;
    lineWidthUnits: Unit,
    lineWidthMinPixels: number;
};

/** A style source is a set of accessors plus a key describing them */
export type PolygonStyle = {
    fillColorForId: ColorForId;
    lineColorForId: ColorForId;
    lineWidthForId: NumberForId;
    extrusionHeightForId: NumberForId;
    flags: PolygonFlags;
    styleKey: string;
};


export type PathFlags = {
    capRounded: boolean;
    jointRounded: boolean;
    widthUnits: Unit;
}


export type PathStyle = {
    lineColorForId: ColorForId;
    lineWidthForId: NumberForId;
    flags: PathFlags;
    styleKey: string;
};


export type PointFlags = {
    filled: boolean;
    stroked: boolean;
    radiusUnits: Unit,
    lineWidthUnits: Unit,

}

export type PointStyle = {
    fillColorForId: ColorForId;
    lineColorForId: ColorForId;
    lineWidthForId: NumberForId;
    radiusForId: NumberForId;
    flags: PointFlags;
    styleKey: string;
}



