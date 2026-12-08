import React, {createContext, useContext} from "react";
import type {ExplainerKey} from "./texts/index.ts";
import {TabLink} from "../links/Links.tsx";
import {LayoutTab} from "../../flex-layout/flex-layout-context/layout-tabs.ts";


/** Opens another explainer in the current pop-up; provided by ExplainerPopover. */
export const ExplainerNavContext = createContext<(key: ExplainerKey) => void>(() => {});

/** Link inside an explainer body that shows another explainer in the same pop-up. */
export const SeeAlso: React.FC<{ id: ExplainerKey; children: React.ReactNode }> = ({id, children}) => {
    const navigate = useContext(ExplainerNavContext);
    return (
        <button type="button" className="info-term" onClick={() => navigate(id)}>
            {children}
        </button>
    );
};

/** Closes the current pop-up; provided by ExplainerPopover. */
export const ExplainerCloseContext = createContext<() => void>(() => {});

/** Link inside an explainer body that closes the pop-up and opens the sources tab. */
export const SourcesLink: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const close = useContext(ExplainerCloseContext);
    return <TabLink tab={LayoutTab.Sources} onClick={close}>{children}</TabLink>;
};
