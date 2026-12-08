import React from "react";
import {TabNode} from "flexlayout-react";
import {useTabNodeRect} from "../component-ui/flex-layout/flex-layout-context/layout-hooks.ts";

import bgLeft from "../assets/backgrounds/bg-left.svg";
import bgRight from "../assets/backgrounds/bg-right.svg";


interface PageBackgroundProps {
    node: TabNode;
    children: React.ReactNode;
    /** width of the centered content column, the illustrations fill the gutters beside it */
    contentWidth?: number;
    /** below this tab width the gutters are too narrow, so the illustrations are hidden */
    minTabWidth?: number;
    /** shifts both illustrations up (positive) or down (negative), in px */
    bottomOffset?: number;
    /** pulls both illustrations towards the window edges (positive) or the column (negative), in px */
    sideOffset?: number;
    backgroundColor?: string;
    /** outlines the illustration boxes and shows the live values */
    debug?: boolean;
}


/**
 * Static page background with an illustration in each gutter beside the centered content column.
 * The illustrations sit in a frame exactly as large as the tab, so they always stand on its bottom edge,
 * while the page itself scrolls in its own layer on top. Sizes come from the tab node (live values),
 * all knobs are props, so they can be changed in the React DevTools.
 * Uses useTabNodeRect, so the wrapped page must not subscribe to the node's rect itself.
 */
const PageBackground: React.FC<PageBackgroundProps> = ({
                                                           node,
                                                           children,
                                                           contentWidth = 1000,
                                                           minTabWidth = 1400,
                                                           bottomOffset = 0,
                                                           sideOffset = 0,
                                                           backgroundColor = "#EEF2F7",
                                                           debug = false,
                                                       }) => {

    const {width: tabWidth, height: tabHeight} = useTabNodeRect(node);
    const gutterWidth = Math.max(0, (tabWidth - contentWidth) / 2);
    const showIllustrations = tabWidth >= minTabWidth;

    const illustrationStyle: React.CSSProperties = {
        position: "absolute",
        bottom: bottomOffset,
        width: gutterWidth,
        height: "auto",
        pointerEvents: "none",
        outline: debug ? "1px dashed red" : undefined,
    };

    return (
        <div
            style={{position: "relative", height: "100%", overflow: "hidden", backgroundColor}}
            // live values, readable in the elements panel
            data-tab-width={tabWidth}
            data-tab-height={tabHeight}
            data-gutter-width={gutterWidth}
        >
            {showIllustrations && (
                <>
                    <img src={bgLeft} alt="" style={{...illustrationStyle, left: -sideOffset}}/>
                    <img src={bgRight} alt="" style={{...illustrationStyle, right: -sideOffset}}/>
                </>
            )}

            {/* the scrolling layer, later in the DOM so it stacks above the illustrations */}
            <div style={{position: "absolute", inset: 0, overflow: "auto"}}>
                {children}
            </div>

            {debug && (
                <div style={{
                    position: "absolute", top: 4, left: 4, zIndex: 2, padding: "2px 6px",
                    font: "11px monospace", background: "rgba(255,255,255,0.85)", pointerEvents: "none",
                }}>
                    tab {Math.round(tabWidth)}×{Math.round(tabHeight)} · gutter {Math.round(gutterWidth)}
                    {showIllustrations ? "" : ` · hidden (< ${minTabWidth})`}
                </div>
            )}
        </div>
    );
};

export default PageBackground;
