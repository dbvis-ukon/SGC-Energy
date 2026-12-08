import {CLUSTER_LAYER_ID} from "../layer-context-helper.ts";


/**
 * Only 'cluster' is produced today — building badges overlapped too easily on
 * narrow footprints. Kept for borough/city labels at lower zoom levels later.
 */
export const BadgeKind = {
    Cluster: 'cluster',
    Borough: 'borough',
} as const;

export type BadgeKind = (typeof BadgeKind)[keyof typeof BadgeKind];


/** Structural: what exists and where. Stable per quarter / per active cluster. */
export type BadgeAnchor = {
    key: string;
    kind: BadgeKind;
    /** Domain id within its kind. */
    id: string;
    /** GeoJSON order: [lon, lat]. */
    position: [number, number];
    hidden: boolean;
};

export const badgeKey = (kind: BadgeKind, id: string): string => `${kind}:${id}`;

export const getLayerIdFromAnchor = (anchor: BadgeAnchor): string => {
    switch (anchor.kind) {
        case BadgeKind.Cluster:
            return CLUSTER_LAYER_ID
        case BadgeKind.Borough:
            return "" // doesn't exist yet
    }
}


