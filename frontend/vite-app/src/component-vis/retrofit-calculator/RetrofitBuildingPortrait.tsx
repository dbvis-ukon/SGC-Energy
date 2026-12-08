import React, {useEffect, useId, useMemo, useRef, useState} from "react";
import {InputHouseDataResponse, MeasureSpec, RoofType} from "../../api-handler/optimization-data-types.ts";
import {CleanBuildingDataTransportType} from "../../api-handler/backend-data-types.ts";
import {ColorValueHex, formatStoreys} from "../helper/display-helper.ts";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";
import {useRetrofitDataContext} from "../../global-data-handler/RetrofitDataContext.tsx";
import {TranslationPath} from "../../translation-handler/translations.ts";
import {EnvelopeKey, PortraitElement, PortraitEnvelope} from "./portrait-envelope.ts";
import RetrofitTooltip, {TooltipAnchor, TooltipContent, TooltipRow} from "./RetrofitTooltip.tsx";

interface RetrofitBuildingPortraitProps {
    currHouse: InputHouseDataResponse;
    envelope: PortraitEnvelope;
    label?: string;
}

interface PortraitTooltip extends TooltipAnchor {
    id: string;
    content: TooltipContent;
}

// One-hue U ramp, not the demand scale, so it reads as magnitude, not verdict.
const U_VALUE_COLORS: { max: number; color: ColorValueHex }[] = [
    {max: 0.20, color: "#E4EDF9"},
    {max: 0.35, color: "#C3D8F0"},
    {max: 0.60, color: "#9CBDE4"},
    {max: 1.00, color: "#6F9BD3"},
    {max: 1.50, color: "#4B79BB"},
    {max: 2.50, color: "#325A90"},
];
const U_COLOR_MAX: ColorValueHex = "#1F3D63";
const getUValueColor = (u: number): ColorValueHex =>
    U_VALUE_COLORS.find((s) => u <= s.max)?.color ?? U_COLOR_MAX;

const OUTLINE = "#5A6676";
const NEIGHBOR_FILL = "#C8CDD4";
const NEIGHBOR_ROOF = "#B3B9C1";
const NEIGHBOR_WINDOW = "#DFE3E8";
const NEIGHBOR_HEIGHT_SHARE = 0.88;
const UNHEATED_FILL = "#E6E8EB";

const INSULATION_FILL: ColorValueHex = "#FFD60A";
const INSULATION_LINE: ColorValueHex = "#3A3A3A";
const INSULATION_EXAGGERATION = 1;
// room reserved above and below for drawn layers, so both states share one scale
const INSULATION_RESERVE_M = 0.3 * INSULATION_EXAGGERATION;
const OPENING_REPLACED_W = 1.5;

// viewport the house is fitted into
const VIEW_W = 268;
const VIEW_H = 200;
const PAD_X = 34;   // room for neighbour blocks either side
const PAD_TOP = 8;
const PAD_BOTTOM = 4;
const ENVELOPE_LINE_W = 3;

const OFFSET_WIDTH_SHARE = 0.5;  // share of a hidden part's width shifted out
const OVERLAP_TOL_M = 0.1;
const FLAT_RISE_M = 0.4;

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));

type LayerSide = "outer" | "inner" | "core";

const SPEC_SIDE: Partial<Record<MeasureSpec, LayerSide>> = {
    warm_roof: "outer",
    warm_roof_replace: "outer",
    rafter_and_extra_layer: "inner",
    i_joists: "core",
    accessible: "outer",
    nonaccessible: "outer",
    accessible_replace: "outer",
    etics: "outer",
    etics_replace: "outer",
    cavity_fill: "core",
    interior: "inner",
    top_screed: "inner",
    top_floorboards: "inner",
    below: "outer",
    below_clad: "outer",
};

// TABULA gives no position for existing insulation: typical side per element
const EXISTING_SIDE: Partial<Record<EnvelopeKey, LayerSide>> = {
    roof: "core",
    ceiling: "outer",
    ext_wall: "outer",
    floor: "inner",
    cellar_ceiling: "outer",
};

type Layers = Partial<Record<LayerSide, number>>;

// Drawn band thickness (px) per side of an element incl. existing insulation, to the house's scale.
const layersOf = (key: EnvelopeKey, el: PortraitElement, pxPerM: number): Layers => {
    const layers: Layers = {};
    const add = (side: LayerSide | undefined, d: number) => {
        if (side && d > 0) layers[side] = (layers[side] ?? 0) + d * pxPerM * INSULATION_EXAGGERATION;
    };
    add(EXISTING_SIDE[key], el.dExisting);
    for (const m of el.insulation) add(SPEC_SIDE[m.spec], m.d);
    return layers;
};

// Local y offset of a band relative to its element line.
const sideOffset = (side: LayerSide, t: number, inwardPositive: boolean): number =>
    side === "core" ? -t / 2 : (side === "inner") === inwardPositive ? 0 : -t;

interface InsulationBandProps {
    x: number;
    y: number;
    length: number;
    thickness: number;
    angle: number;   // degrees, band runs along local x
    offset: number;  // local y of the band's near edge
    tipId?: string;
}

// Yellow insulation layer with the loop hatch of technical drawings.
const InsulationBand: React.FC<InsulationBandProps> = ({x, y, length, thickness, angle, offset, tipId}) => {
    const id = `ins-${useId().replace(/[^a-zA-Z0-9_-]/g, "")}`;
    const pitch = thickness * 0.8;
    const h = thickness;
    return (
        <g transform={`translate(${x} ${y}) rotate(${angle})`}>
            <defs>
                <pattern id={id} patternUnits="userSpaceOnUse" width={pitch} height={h} y={offset}>
                    <rect width={pitch} height={h} fill={INSULATION_FILL}/>
                    <path d={`M0,${h} C${2 * pitch},${-h / 3} ${-pitch},${-h / 3} ${pitch},${h}`}
                          fill="none" stroke={INSULATION_LINE} strokeWidth={0.35}/>
                </pattern>
            </defs>
            <rect x={0} y={offset} width={length} height={h} fill={`url(#${id})`}
                  stroke={OUTLINE} strokeWidth={0.6} data-tip={tipId}/>
        </g>
    );
};

interface PartShape {
    id: number;
    x0: number;          // facade start along the front (m)
    x1: number;          // facade end (m)
    depth: number;       // behind the front line (m)
    isFront: boolean;
    eave: number;       // m above ground
    rise: number;        // drawn roof rise above the eave (m)
    roofType: RoofType;
    storeys: number;
    pitch: number | null;
    offset: number;      // drawn shift to the right (m)
}

const storeyHeight = (s: PartShape): number => s.eave / s.storeys;

// Shifts each rear part so a share of it sticks out past the right edge of its covers.
const assignOffsets = (shapes: PartShape[]): PartShape[] => {
    const placed: PartShape[] = [];
    for (const s of [...shapes].sort((a, b) => a.depth - b.depth)) {
        const width = s.x1 - s.x0;
        let offset = 0;
        if (!s.isFront) {
            // repeat until no front part covers the visible share any more
            for (;;) {
                const x0 = s.x0 + offset;
                const covers = placed.filter((p) =>
                    x0 < p.x1 + p.offset - OVERLAP_TOL_M && x0 + width > p.x0 + p.offset + OVERLAP_TOL_M);
                const edge = Math.max(-Infinity, ...covers.map((p) => p.x1 + p.offset));
                const next = edge - OFFSET_WIDTH_SHARE * width - s.x0;
                if (next <= offset + OVERLAP_TOL_M) break;
                offset = next;
            }
        }
        placed.push({...s, offset});
    }
    return placed;
};

// Drawing shapes per building part; none without a front.
const buildPartShapes = (building: CleanBuildingDataTransportType, house: InputHouseDataResponse): PartShape[] => {
    if (!building.front) return [];
    const positions = new Map(building.front.parts.map((p) => [p.part_id, p]));
    const roofFaces = building.surfaces.roof_area;

    const shapes = building.volume.parts.flatMap((part): PartShape[] => {
        const pos = positions.get(part.part_id);
        const roofType = house.part_roof_types[String(part.part_id)];
        if (!pos || !roofType || part.eave_height <= 0) return [];
        const x0 = pos.is_front ? pos.front_left : pos.left;
        const x1 = pos.is_front ? pos.front_right : pos.right;
        const width = x1 - x0;
        // ridge rise of a gable prism: 2 · roof volume / base area
        const rawRise = part.base_area > 0 ? 2 * part.roof_volume / part.base_area : 0;
        const faces = roofFaces.filter((f) => f.part_id === part.part_id);
        const faceArea = faces.reduce((s, f) => s + f.area, 0);
        return [{
            id: part.part_id,
            x0,
            x1,
            depth: pos.depth_min,
            isFront: pos.is_front,
            eave: part.eave_height,
            rise: roofType === "FR" ? 0 : clamp(rawRise, 0, width * 0.6),
            roofType,
            // part_storeys is emptied when the user edits n_f
            storeys: Math.max(house.part_storeys[String(part.part_id)] ?? house.n_f, 1),
            pitch: faceArea > 0 ? faces.reduce((s, f) => s + f.area * f.inclination, 0) / faceArea : null,
            offset: 0,
        }];
    });
    if (shapes.length === 0) console.warn(`[Retrofit] No drawable parts for building ${building.id}`);
    return assignOffsets(shapes);
};


// Joins words as "a, b and c".
const joinWithAnd = (words: string[], and: string): string =>
    words.length <= 1 ? words.join("") : `${words.slice(0, -1).join(", ")} ${and} ${words[words.length - 1]}`;

interface BandSegment {
    x: number;
    y: number;
    length: number;
    angle: number;
    inwardPositive: boolean;  // local +y points into the heated zone
}

const RetrofitBuildingPortrait: React.FC<RetrofitBuildingPortraitProps> = ({
                                                                               currHouse,
                                                                               envelope,
                                                                               label,
                                                                           }: RetrofitBuildingPortraitProps) => {

    const {t, tl, numberFormatHelper} = useTranslationContext();
    const {buildings} = useRetrofitDataContext(); // buildings of the retrofit quarter

    const building = buildings[String(currHouse.id)];
    const shapes = useMemo(
        () => building ? buildPartShapes(building, currHouse) : [],
        [building, currHouse]
    );

    const containerRef = useRef<HTMLElement>(null);
    const [selected, setSelected] = useState<PortraitTooltip | null>(null);
    const [hovered, setHovered] = useState<PortraitTooltip | null>(null);
    const shown = hovered ?? selected;

    useEffect(() => {
        if (!selected) return;
        const close = (e: MouseEvent) => {
            if (!containerRef.current?.contains(e.target as Node)) setSelected(null);
        };
        document.addEventListener("click", close);
        return () => document.removeEventListener("click", close);
    }, [selected]);

    const front = building?.front;
    if (!front || shapes.length === 0) return null;

    // data-tip only holds an id, the content is looked up here
    const tips = new Map<string, TooltipContent>();

    // Stores tooltip content and returns its id for the data-tip attribute.
    const register = (id: string, content: TooltipContent): string => {
        tips.set(id, content);
        return id;
    };

    // Tooltip of an element: existing insulation, applied measures, U of this state.
    const tip = (key: EnvelopeKey, extra: TooltipRow[] = [], id: string = key): string => {
        const el = envelope[key];
        const cm = (d: number) => `${numberFormatHelper(d * 100, 0)} ${t(tl.units.cm)}`;
        return register(id, {
            title: t(`measureLabels.${key}` as TranslationPath),
            rows: [
                ...(el.dExisting > 0 ? [{label: t(tl.retroFitResult.insulation_legend), value: cm(el.dExisting)}] : []),
                ...el.insulation.map((m) => ({label: t(`measureSpecs.${m.spec}` as TranslationPath), value: cm(m.d)})),
                ...(el.spec ? [{label: t(`measureSpecs.${el.spec}` as TranslationPath)}] : []),
                {label: t(tl.retroFitResult.u_value), value: `${numberFormatHelper(el.U, 2)} ${t(tl.units.w_sqm_k)}`},
                ...extra,
            ],
        });
    };

    const bands = (key: EnvelopeKey, segments: BandSegment[], extra: TooltipRow[] = [], id: string = key) => {
        const tipId = tip(key, extra, id);
        return Object.entries(layersOf(key, envelope[key], scale)).flatMap(([side, thickness]) => segments.map((s, i) => (
            <InsulationBand key={`${key}-${side}-${i}`} x={s.x} y={s.y} length={s.length} angle={s.angle}
                            thickness={thickness}
                            offset={sideOffset(side as LayerSide, thickness, s.inwardPositive)}
                            tipId={tipId}/>
        )));
    };

    // Tooltip of the element under the pointer, placed above it.
    const tooltipAt = (e: React.MouseEvent): PortraitTooltip | null => {
        const id = (e.target as Element).closest("[data-tip]")?.getAttribute("data-tip");
        const content = id ? tips.get(id) : undefined;
        const rect = containerRef.current?.getBoundingClientRect();
        if (!id || !content || !rect) return null;
        return {id, content, x: e.clientX - rect.left, y: e.clientY - rect.top};
    };

    // Toggles the tooltip of the clicked element; clicks elsewhere close it.
    const handleClick = (e: React.MouseEvent) => {
        const hit = tooltipAt(e);
        setSelected(hit && selected?.id !== hit.id ? hit : null);
    };

    // Shows the tooltip while hovering with a mouse (desktop only).
    const handleHover = (e: React.PointerEvent) => {
        if (e.pointerType === "mouse") setHovered(tooltipAt(e));
    };

    const minX = Math.min(...shapes.map((s) => s.x0));
    const maxX = Math.max(...shapes.map((s) => s.x1 + s.offset));
    const maxTop = Math.max(...shapes.map((s) => s.eave + s.rise));

    const cellarM = currHouse.has_cellar
        ? Math.min(...shapes.map(storeyHeight)) : 0;

    const fitHeightM = maxTop + cellarM + 2 * INSULATION_RESERVE_M;
    const scale = Math.min((VIEW_W - 2 * PAD_X) / (maxX - minX), (VIEW_H - PAD_TOP - PAD_BOTTOM) / fitHeightM);
    const groundY = VIEW_H - PAD_BOTTOM - (cellarM + INSULATION_RESERVE_M) * scale;
    const originX = (VIEW_W - (maxX - minX) * scale) / 2 - minX * scale;
    const toX = (m: number) => originX + m * scale;
    const toY = (m: number) => groundY - m * scale;

    const frontShapes = shapes.filter((s) => s.isFront);
    const doorShape = frontShapes.reduce<PartShape | undefined>(
        (best, s) => (!best || s.x1 - s.x0 > best.x1 - best.x0 ? s : best), undefined);

    // window rhythm from the envelope: total panes spread over four facades and the tallest part
    const winArea = currHouse.envl.window.A;
    // opt always sets av for windows
    const winAv = winArea.av!;
    const panesPerRowRef = winArea.total / winAv / 4 / Math.max(...shapes.map((s) => s.storeys));
    const refWidthM = front.width;
    const paneSideM = Math.sqrt(winAv);

    const baseKey: EnvelopeKey = currHouse.has_cellar ? "cellar_ceiling" : "floor";
    const wallColor = getUValueColor(envelope.ext_wall.U);
    const roofColor = getUValueColor(envelope.roof.U);
    const ceilingColor = getUValueColor(envelope.ceiling.U);
    const winColor = getUValueColor(envelope.window.U);
    const doorColor = getUValueColor(envelope.door.U);
    const baseColor = getUValueColor(envelope[baseKey].U);
    const winReplaced = envelope.window.spec != null;
    const doorReplaced = envelope.door.spec != null;

    // Rear parts first, so front parts cover them.
    const renderPart = (s: PartShape) => {
        const left = toX(s.x0 + s.offset);
        const right = toX(s.x1 + s.offset);
        const w = right - left;
        const baseY = toY(0);
        const eaveY = toY(s.eave);
        const ridgeY = toY(s.eave + s.rise);
        const hBox = baseY - eaveY;
        const floorH = hBox / s.storeys;
        const overhang = clamp(w * 0.045, 2, 8);
        const isPitched = s.rise >= FLAT_RISE_M;

        const perRow = clamp(Math.round(panesPerRowRef * (s.x1 - s.x0) / refWidthM), 1, clamp(Math.floor(w / 26), 1, 6));
        const winW = clamp(paneSideM * scale, 5, (w / perRow) * 0.62);
        const winH = clamp(paneSideM * scale, 5, floorH * 0.5);

        const hasDoor = s === doorShape;
        const doorW = clamp(1.0 * scale, 6, w * 0.2);
        const doorH = clamp(2.1 * scale, 10, floorH * 0.8);
        const doorX = (left + right) / 2 - doorW / 2;

        const eaveL = left - overhang;
        const eaveR = right + overhang;
        const mid = (left + right) / 2;
        const gable = `${eaveL},${eaveY} ${mid},${ridgeY} ${eaveR},${eaveY}`;
        const pitchRows: TooltipRow[] = s.pitch != null
            ? [{label: t(tl.retroFitResult.roof_pitch), value: `${numberFormatHelper(s.pitch, 0)}°`}] : [];
        const slope = Math.hypot(mid - eaveL, eaveY - ridgeY);
        const slopeAngle = Math.atan2(eaveY - ridgeY, mid - eaveL) * 180 / Math.PI;

        const roofBands = s.roofType === "UC" ? []
            : isPitched ? bands("roof", [
                {x: eaveL, y: eaveY, length: slope, angle: -slopeAngle, inwardPositive: true},
                {x: mid, y: ridgeY, length: slope, angle: slopeAngle, inwardPositive: true},
            ], pitchRows, `roof-${s.id}`)
            : bands("roof", [{x: eaveL, y: eaveY - 4, length: w + overhang * 2, angle: 0, inwardPositive: true}]);
        const wallBands = bands("ext_wall", [
            {x: left, y: baseY, length: hBox, angle: -90, inwardPositive: true},
            {x: right, y: eaveY, length: hBox, angle: 90, inwardPositive: true},
        ]);
        const ceilingBands = s.roofType === "UC"
            ? bands("ceiling", [{x: left, y: eaveY, length: w, angle: 0, inwardPositive: true}]) : [];
        const baseBands = bands(baseKey, [{x: left, y: baseY, length: w, angle: 0, inwardPositive: false}]);

        return (
            <g key={s.id}>
                {s.roofType === "UC" ? (
                    isPitched && (
                        <polygon points={gable} fill={UNHEATED_FILL} stroke={OUTLINE} strokeWidth={1}
                                 strokeLinejoin="round"
                                 data-tip={register(`attic-${s.id}`, {
                                     title: t(tl.retroFitResult.attic_unheated),
                                     rows: pitchRows,
                                 })}/>
                    )
                ) : isPitched ? (
                    <polygon points={gable} fill={roofColor} stroke={OUTLINE} strokeWidth={1} strokeLinejoin="round"
                             data-tip={tip("roof", pitchRows, `roof-${s.id}`)}/>
                ) : (
                    <rect x={eaveL} y={eaveY - 4} width={w + overhang * 2} height={4}
                          fill={roofColor} stroke={OUTLINE} strokeWidth={1} data-tip={tip("roof")}/>
                )}

                {currHouse.has_cellar && (
                    <rect x={left} y={baseY} width={w} height={cellarM * scale}
                          fill={UNHEATED_FILL} stroke={OUTLINE} strokeWidth={0.7}
                          data-tip={register("cellar", {title: t(tl.retroFitResult.cellar_unheated), rows: []})}/>
                )}

                <rect x={left} y={eaveY} width={w} height={hBox} fill={wallColor} stroke={OUTLINE} strokeWidth={1}
                      data-tip={tip("ext_wall")}/>

                <g data-tip={tip("window")}>
                    {Array.from({length: s.storeys}, (_, floor) => {
                        const rowY = baseY - (floor + 1) * floorH + (floorH - winH) / 2;
                        return Array.from({length: perRow}, (_, i) => {
                            const x = left + ((i + 0.5) * w) / perRow - winW / 2;
                            // the door owns the middle of the ground floor
                            if (hasDoor && floor === 0 && x < doorX + doorW + 3 && x + winW > doorX - 3) return null;
                            return <rect key={`${floor}-${i}`} x={x} y={rowY} width={winW} height={winH}
                                         fill={winColor} stroke={winReplaced ? INSULATION_LINE : OUTLINE}
                                         strokeWidth={winReplaced ? OPENING_REPLACED_W : 0.7} rx={0.8}/>;
                        });
                    })}
                </g>

                {hasDoor && (
                    <rect x={doorX} y={baseY - doorH} width={doorW} height={doorH}
                          fill={doorColor} stroke={doorReplaced ? INSULATION_LINE : OUTLINE}
                          strokeWidth={doorReplaced ? OPENING_REPLACED_W : 0.8} rx={0.8}
                          data-tip={tip("door")}/>
                )}

                {s.roofType === "UC" && (
                    <line x1={left} y1={eaveY} x2={right} y2={eaveY} stroke={ceilingColor}
                          strokeWidth={ENVELOPE_LINE_W} strokeLinecap="round" data-tip={tip("ceiling")}/>
                )}

                <line x1={left} y1={baseY} x2={right} y2={baseY} stroke={baseColor}
                      strokeWidth={ENVELOPE_LINE_W} strokeLinecap="round" data-tip={tip(baseKey)}/>

                {/* insulation last, so nothing of this part covers it */}
                {roofBands}
                {wallBands}
                {ceilingBands}
                {baseBands}
            </g>
        );
    };

    // neighbours give way where an offset rear part or an exterior wall layer sticks out
    const wallOuter = layersOf("ext_wall", envelope.ext_wall, scale).outer ?? 0;
    const frontLeft = Math.min(...shapes.map((s) => toX(s.x0 + s.offset))) - wallOuter;
    const frontRight = Math.max(...shapes.map((s) => toX(s.x1 + s.offset))) + wallOuter;

    // Draws a row of grey neighbour houses the size of the front part, cut off by the frame.
    const renderNeighbors = (side: "left" | "right", ref: PartShape) => {
        const houseW = (ref.x1 - ref.x0) * scale;
        if (houseW <= 0) return null;
        const eaveY = toY(ref.eave * NEIGHBOR_HEIGHT_SHARE);
        const roofH = ref.rise >= FLAT_RISE_M ? ref.rise * NEIGHBOR_HEIGHT_SHARE * scale : 0;
        const floorH = (groundY - eaveY) / ref.storeys;
        const cols = clamp(Math.round(panesPerRowRef * (ref.x1 - ref.x0) / refWidthM), 1, clamp(Math.floor(houseW / 26), 1, 6));
        const paneS = paneSideM * scale * NEIGHBOR_HEIGHT_SHARE;
        const winW = clamp(paneS, 5, (houseW / cols) * 0.62);
        const winH = clamp(paneS, 5, floorH * 0.5);

        const lefts: number[] = [];
        for (let i = 0; i < 20; i++) {
            const l = side === "left" ? frontLeft - 4 - (i + 1) * houseW - i * 4 : frontRight + 4 + i * (houseW + 4);
            if (l + houseW <= 0 || l >= VIEW_W) break;
            lefts.push(l);
        }

        return lefts.map((l) => (
            <g key={`${side}-${l}`}>
                <rect x={l} y={eaveY} width={houseW} height={groundY - eaveY}
                      fill={NEIGHBOR_FILL} stroke={OUTLINE} strokeWidth={0.7}/>
                {roofH > 0 ? (
                    <polygon points={`${l},${eaveY} ${l + houseW / 2},${eaveY - roofH} ${l + houseW},${eaveY}`}
                             fill={NEIGHBOR_ROOF} stroke={OUTLINE} strokeWidth={0.7} strokeLinejoin="round"/>
                ) : (
                    <rect x={l} y={eaveY - 3} width={houseW} height={3}
                          fill={NEIGHBOR_ROOF} stroke={OUTLINE} strokeWidth={0.7}/>
                )}
                {Array.from({length: ref.storeys}, (_, row) =>
                    Array.from({length: cols}, (_, c) => (
                        <rect key={`${row}-${c}`} x={l + (c + 0.5) * houseW / cols - winW / 2}
                              y={groundY - (row + 1) * floorH + (floorH - winH) / 2} width={winW} height={winH}
                              fill={NEIGHBOR_WINDOW} stroke={OUTLINE} strokeWidth={0.4} strokeOpacity={0.5} rx={0.8}/>
                    )))}
            </g>
        ));
    };

    return (
        <figure ref={containerRef} onClick={handleClick}
                style={{margin: 0, flexShrink: 1, minWidth: 0, position: "relative"}}>
            {label && (
                <div style={{fontWeight: 600, fontSize: 13, marginBottom: 4, textAlign: "center"}}>{label}</div>
            )}
            <svg
                viewBox={`0 0 ${VIEW_W} ${VIEW_H}`}
                width={VIEW_W}
                height={VIEW_H}
                role="img"
                aria-label={label ?? t(tl.retroFitResult.elevation)}
                style={{maxWidth: "100%", height: "auto", display: "block"}}
                onPointerMove={handleHover}
                onPointerLeave={() => setHovered(null)}
            >
                {front.neighbor_left && doorShape && renderNeighbors("left", doorShape)}
                {front.neighbor_right && doorShape && renderNeighbors("right", doorShape)}

                <line x1={4} y1={groundY} x2={VIEW_W - 4} y2={groundY} stroke={OUTLINE} strokeWidth={1.2}/>

                {[...shapes].sort((a, b) => b.depth - a.depth).map(renderPart)}
            </svg>
            {shown && (
                <RetrofitTooltip anchor={shown} content={shown.content}/>
            )}
        </figure>
    );
};

interface RetrofitPortraitCaptionProps {
    currHouse: InputHouseDataResponse;
}

// Shared caption: parts, neighbours, storeys, attic and cellar of the drawn house.
export const RetrofitPortraitCaption: React.FC<RetrofitPortraitCaptionProps> = ({currHouse}) => {
    const {t, tl} = useTranslationContext();
    const {buildings} = useRetrofitDataContext(); // buildings of the retrofit quarter

    const building = buildings[String(currHouse.id)];
    const shapes = useMemo(
        () => building ? buildPartShapes(building, currHouse) : [],
        [building, currHouse]
    );

    const front = building?.front;
    if (!front || shapes.length === 0) return null;

    const rf = tl.retroFitResult;
    const neighborSides = [
        front.neighbor_left && t(rf.side_left),
        front.neighbor_right && t(rf.side_right),
        front.neighbor_front && t(rf.side_front),
        front.neighbor_back && t(rf.side_back),
    ].filter((s): s is string => !!s);
    const neighborText = neighborSides.length === 0 ? t(rf.detached)
        : `${t(neighborSides.length === 1 ? rf.neighbor_house : rf.neighbor_houses)} ${joinWithAnd(neighborSides, t(rf.and))}`;
    const captionFacts = [
        shapes.length > 1 ? `${shapes.length} ${t(rf.building_parts)}` : null,
        neighborText,
        `${formatStoreys(currHouse)} ${t(rf.heated_storeys)}`,
        shapes.some((s) => s.roofType === "UC") ? t(rf.attic_unheated_short) : null,
        t(currHouse.has_cellar ? rf.cellar_unheated_short : rf.no_cellar),
    ].filter((f): f is string => !!f);

    return (
        <div style={{fontSize: 11, color: "#aaa", marginTop: 4, textAlign: "center"}}>
            {captionFacts.join(" · ")}
        </div>
    );
};

interface RetrofitPortraitLegendProps {
    showInsulation?: boolean;
}

// Shared legend: U ramp (light = low loss) and the insulation hatch.
export const RetrofitPortraitLegend: React.FC<RetrofitPortraitLegendProps> = ({showInsulation = false}) => {
    const {t, tl} = useTranslationContext();
    return (
        <div style={{display: "flex", alignItems: "center", gap: 6, marginTop: 8, fontSize: 10, color: "#aaa", flexWrap: "wrap"}}>
            <span>{t(tl.retroFitResult.u_legend_title)}</span>
            <span>{t(tl.retroFitResult.u_legend_low)}</span>
            <div style={{display: "flex", flex: "1 1 80px", minWidth: 80, height: 7, borderRadius: 2, overflow: "hidden"}}>
                {[...U_VALUE_COLORS.map((s) => s.color), U_COLOR_MAX].map((c) => (
                    <div key={c} style={{flex: 1, background: c}}/>
                ))}
            </div>
            <span>{t(tl.retroFitResult.u_legend_high)}</span>
            {showInsulation && (
                <>
                    <svg width={24} height={10} style={{marginLeft: 8}}>
                        <InsulationBand x={0} y={0} length={24} thickness={10} angle={0} offset={0}/>
                    </svg>
                    <span>{t(tl.retroFitResult.insulation_legend)}</span>
                </>
            )}
        </div>
    );
};

export default RetrofitBuildingPortrait;
