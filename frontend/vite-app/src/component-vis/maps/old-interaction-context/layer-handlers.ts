import {
    BaseDisplayText,
    IdClickHandler,
    IdHoverHandler,
    MapTooltipType,
    SelectionUpdateMode
} from "./interaction-types.ts";
import {useCallback} from "react";

export function createLayerHandlers(args: {
    layerId: string;
    /*link: Linker;*/
    metaById: Map<string, BaseDisplayText[]>;
    setHighlightForLayer: (layerId: string, ids: Iterable<string>) => void;
    updateSelectionForLayer: (layerId: string, ids: Iterable<string>, mode?: SelectionUpdateMode) => void;
    clearHighlighting: () => void;
    setTooltip: (newTooltip: MapTooltipType) => void
}) {
    const {layerId, metaById, setHighlightForLayer, updateSelectionForLayer, clearHighlighting, setTooltip} = args;

    const emptyTooltip: MapTooltipType = {x: 0, y: 0, title: "", lines: []}

    const onHoverId: IdHoverHandler = useCallback((srcLayerId, id, info) => {

        if (!id || !info) {
            clearHighlighting();
            setTooltip(emptyTooltip);
            return;
        }
        setHighlightForLayer(srcLayerId, [id])
        // TODO: add linking here!

        const lines = metaById.get(id) ?? [];
        setTooltip({x: info.x ?? 0, y: info.y ?? 0, title: `${srcLayerId} info`, lines});
    }, [clearHighlighting, setTooltip, metaById, setHighlightForLayer]);

    const onClickId: IdClickHandler = useCallback((srcLayerId, id) => {

        if (srcLayerId == 'osm_edges') {
            // select edge
            updateSelectionForLayer(srcLayerId, [id]);
            // select nodes belonging to edge
            let nodeIds = (metaById.get(id) ?? [])
                .filter(m => m.label == 'From' || m.label == 'To')
                .map(val => val.value)

            updateSelectionForLayer('osm_nodes', nodeIds, 'append');
        } else if (srcLayerId == 'osm_nodes') {
            updateSelectionForLayer(srcLayerId, [id]);
        } else {
            console.log(`clicked ${srcLayerId}`, id);
        }
    }, [layerId, updateSelectionForLayer]);

    return {onHoverId, onClickId};
}