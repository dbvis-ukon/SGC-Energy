import React, {useState} from "react";
import {Popover} from "antd";
import {InfoCircleOutlined, LeftOutlined, WarningOutlined} from "@ant-design/icons";


import "./ExplainerInfo.css";
import {useTranslationContext} from "../../../translation-handler/translation-context.tsx";
import {ExplainerKey, explainers} from "./texts/index.ts";
import {ExplainerCloseContext, ExplainerNavContext} from "./explainer-helpers.tsx";

interface InfoIconProps {
    info: ExplainerKey;
    placement?: "top" | "bottom" | "left" | "right" | "topLeft" | "topRight" | "bottomLeft" | "bottomRight";
    variant?: "info" | "warning";
}

// Explainer pop-up around any trigger, with back navigation for SeeAlso links.
const ExplainerPopover: React.FC<InfoIconProps & { children: React.ReactElement }> = (
    {info, placement = "top", variant = "info", children}
) => {
    const {locale} = useTranslationContext();
    const [open, setOpen] = useState(false);
    const [history, setHistory] = useState<ExplainerKey[]>([info]);
    const entry = explainers[history[history.length - 1]][locale];
    const previous = history.length > 1 ? explainers[history[history.length - 2]][locale] : null;

    return (
        <Popover
            trigger="click"
            open={open}
            onOpenChange={setOpen}
            placement={placement}
            zIndex={3100} // above the scenario map sidebar (3000)
            title={
                <div className="info-popover-title">
                    {previous && (
                        <button type="button" className="info-popover-back"
                                onClick={() => setHistory((h) => h.slice(0, -1))}>
                            <LeftOutlined/> {previous.title}
                        </button>
                    )}
                    <div className={`info-popover-heading info-popover-heading--${variant}`}>
                        {variant === "warning" ? <WarningOutlined/> : <InfoCircleOutlined/>}
                        {entry.title}
                    </div>
                </div>
            }
            content={
                <ExplainerNavContext.Provider value={(key) => setHistory((h) => [...h, key])}>
                    <ExplainerCloseContext.Provider value={() => setOpen(false)}>
                        <div className="info-popover-body">{entry.body}</div>
                    </ExplainerCloseContext.Provider>
                </ExplainerNavContext.Provider>
            }
            afterOpenChange={(open) => !open && setHistory([info])}
        >
            {children}
        </Popover>
    );
};

/** Just the icon with its pop-up, e.g. for form labels or table headers. */
export const ExplainerInfoIcon: React.FC<InfoIconProps> = ({info, placement, variant = "info"}) => {
    const {locale} = useTranslationContext();

    return (
        <ExplainerPopover info={info} placement={placement} variant={variant}>
            <button
                type="button"
                className={`info-icon-btn info-icon-btn--${variant}`}
                aria-label={explainers[info][locale].title}
                onClick={(e) => e.stopPropagation()}   // don't trigger clicks on a parent row/card
            >
                {variant === "warning" ? <WarningOutlined/> : <InfoCircleOutlined/>}
            </button>
        </ExplainerPopover>
    );
};

interface InfoTextProps extends InfoIconProps {
    children: React.ReactNode;
    display?: "icon" | "underline";
}

/** Text with a pop-up: followed by an info icon, or itself dotted-underlined and clickable. */
export const ExplainerInfoText: React.FC<InfoTextProps> = (
    {info, placement, variant = "info", display = "icon", children}
) => {
    if (display === "underline") {
        return (
            <ExplainerPopover info={info} placement={placement} variant={variant}>
                <button
                    type="button"
                    className={`info-term info-term--${variant}`}
                    onClick={(e) => e.stopPropagation()}
                >
                    {children}
                </button>
            </ExplainerPopover>
        );
    }

    return (
        <span className="info-text">
            {children}
            <ExplainerInfoIcon info={info} placement={placement} variant={variant}/>
        </span>
    );
};
