import React, {useCallback, useRef} from "react";
import {Button} from "antd";
import {MenuFoldOutlined, MenuUnfoldOutlined} from "@ant-design/icons";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";
import {useSwipeToClose} from "../scenario-map/features/sidebar/use-swipe-to-close.ts";


export const COLLAPSED_SIDEBAR_WIDTH = 48;

interface RetrofitSidebarProps {
    children: React.ReactNode;
    width: number;
    collapsed: boolean;
    setCollapsed: (collapsed: boolean) => void;
    /** pinned below the scrolling content, e.g. the calculate button */
    footer?: React.ReactNode;
}

/**
 * Left side panel laid over the page (like the scenario map sidebar), so it never scrolls with the page
 * and always spans the full tab height. Collapses to a narrow strip with a vertical label; the whole strip
 * opens it, a touch swipe to the left closes it.
 */
const RetrofitSidebar: React.FC<RetrofitSidebarProps> = ({children, width, collapsed, setCollapsed, footer}) => {

    const {t, tl} = useTranslationContext();

    const wrapperRef = useRef<HTMLDivElement>(null);
    const close = useCallback(() => setCollapsed(true), [setCollapsed]);
    const swipeHandlers = useSwipeToClose(wrapperRef, !collapsed, close, "left");

    return (
        <div
            ref={wrapperRef}
            className={"retrofit-sidebar" + (collapsed ? " retrofit-sidebar--collapsed" : "")}
            style={{width: collapsed ? COLLAPSED_SIDEBAR_WIDTH : width}}
            // collapsed: the whole strip opens the sidebar, not just the toggle
            onClick={collapsed ? () => setCollapsed(false) : undefined}
            {...swipeHandlers}
        >
            <div className="retrofit-sidebar-header">
                <Button
                    type="text"
                    icon={collapsed ? <MenuUnfoldOutlined/> : <MenuFoldOutlined/>}
                    onClick={e => {
                        e.stopPropagation(); // the collapsed strip would open it again
                        setCollapsed(!collapsed);
                    }}
                    title={t(tl.retroFitSelector.build_data)}
                />
                {!collapsed && (
                    <span className="retrofit-sidebar-title">
                        {t(tl.retroFitSelector.build_data)}
                    </span>
                )}
            </div>

            {/* collapsed strip: say what's inside, so it doesn't look like an empty bar */}
            {collapsed && (
                <div className="retrofit-sidebar-collapsed-label">
                    <span>{t(tl.retroFitSelector.sidebar_collapsed_label)}</span>
                </div>
            )}

            {/* fixed width, so the content doesn't reflow while the width animates */}
            {!collapsed && (
                <>
                    <div className="retrofit-sidebar-body" style={{width}}>
                        {children}
                    </div>
                    {footer && (
                        <div className="retrofit-sidebar-footer" style={{width}}>
                            {footer}
                        </div>
                    )}
                </>
            )}
        </div>
    );
};

export default RetrofitSidebar;
