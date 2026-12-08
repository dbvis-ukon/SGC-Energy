import React from "react";

import "./Links.css";
import {useLayout} from "../../flex-layout/flex-layout-context/layout-hooks.ts";
import {LayoutTab} from "../../flex-layout/flex-layout-context/layout-tabs.ts";


// Placeholder: put the contact address of your own project here (shown on the landing and info pages).
const PROJECT_MAIL = "[E-Mail-Adresse]";

type ExtVariant = "default" | "url" | "highlight" | "heading" | "image" | "on-dark";

/** External link that opens in a new tab; variants are defined in Links.css. */
export const Ext: React.FC<{ href: string; variant?: ExtVariant; children: React.ReactNode }> = (
    {href, variant = "default", children}
) => (
    <a href={href} className={variant === "default" ? "ext-link" : `ext-link--${variant}`}
       target="_blank" rel="noopener noreferrer">
        {children}
    </a>
);

/** Mail address, styled like external links. */
export const Mail: React.FC<{ address: string }> = ({address}) => (
    <a href={`mailto:${address}`} className="ext-link">{address}</a>
);

/** Project contact address, highlighted like in-app links. */
export const ProjectMail: React.FC<{ subject?: string }> = ({subject}) => (
    <a href={`mailto:${PROJECT_MAIL}${subject ? `?subject=${encodeURIComponent(subject)}` : ""}`}
       className="app-link">
        {PROJECT_MAIL}
    </a>
);

/** In-app link that switches to a tab; onClick runs before the switch. */
export const TabLink: React.FC<{ tab: LayoutTab; onClick?: () => void; children: React.ReactNode }> = (
    {tab, onClick, children}
) => {
    const {switchToTab} = useLayout();
    return (
        <a href="#" className="app-link" onClick={(e) => {
            e.preventDefault();
            onClick?.();
            switchToTab(tab);
        }}>
            {children}
        </a>
    );
};
