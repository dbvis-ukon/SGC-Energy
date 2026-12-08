import React from 'react';
import {
    BADGE_ICONS,
    FALLBACK_ICON,
    ICON_BASE_SIZES,
    IconProps,
    iconScaleFor,
    LABEL_FONT_SIZES,
    LABEL_HEIGHT,
    MAX_SCALE,
    MIN_SCALE
} from "./icon-helper.ts";
import {useMapEncodingContext} from "../../../contexts/interaction/encoding-context/MapEncodingContextManager.tsx";


/**
 * One icon unit: glyph plus optional caption. The outer box is fixed so the
 * badge never reflows while the glyph scales — the transform is compositor-only,
 * which keeps a slider drag cheap.
 */
export const BadgeIcon: React.FC<IconProps> = ({iconKey, label, value, domain = [0, 1]}) => {
    const Icon = BADGE_ICONS[iconKey] ?? FALLBACK_ICON;
    const {badgeIconSize} = useMapEncodingContext();
    const ICON_BASE_SIZE = ICON_BASE_SIZES[badgeIconSize];
    const scale = value === undefined || value < 0 ? 1 : iconScaleFor(value, domain);

    return (
        <span
            className="badge-icon"
            style={{
                display: 'inline-flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'flex-end',   // glyph grows upward, caption stays put
                width: ICON_BASE_SIZE * MAX_SCALE,
                height: ICON_BASE_SIZE * MAX_SCALE + (label ? LABEL_HEIGHT : 0),
                flexShrink: 0,
            }}
        >
            <span
                style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    width: ICON_BASE_SIZE,
                    height: ICON_BASE_SIZE,
                }}
            >
                <Icon
                    className={scale === MIN_SCALE ? "icon--disabled" : ""}
                    width={ICON_BASE_SIZE}
                    height={ICON_BASE_SIZE}
                    style={{
                        transform: `scale(${scale})`,
                        transformOrigin: 'center',
                    }}
                    aria-hidden
                    focusable="false"
                />
            </span>

            {label !== undefined && (
                <span className="badge-icon__label" style={{height: LABEL_HEIGHT + 5, lineHeight: `${LABEL_HEIGHT}px`, fontSize: LABEL_FONT_SIZES[badgeIconSize]}}>
                    {label}
                </span>
            )}
        </span>
    );
};