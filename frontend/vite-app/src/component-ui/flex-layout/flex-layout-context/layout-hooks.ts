import React, {createContext, useCallback, useContext, useSyncExternalStore} from "react";
import {Action, ILayoutApi, Model, Rect, TabNode} from "flexlayout-react";
import {LayoutTab} from "./layout-tabs.ts";


export interface ILayoutContext {
    currLayoutModel: Model;
    layoutRef: React.RefObject<ILayoutApi | null>;
    addTabToActiveTabSet: (newName: string, newType: LayoutTab) => string;
    changeName: (nodeId: string, newName: string) => void;
    changeTabComponent: (nodeId: string, newType: LayoutTab) => void;
    switchToTab: (tab: LayoutTab) => void;
}


export const LayoutManagerContext = createContext<ILayoutContext | undefined>(undefined);

export const useLayout = () => {
    const context = useContext(LayoutManagerContext);
    if (!context) {
        throw new Error('useLayout must be used within a LayoutProvider');
    }
    return context;
};


/**
 * Current rect of a tab node, updates on splitter drags AND window resizes.
 * Use once per node: FlexLayout holds only one "resize" listener per node.
 */
export const useTabNodeRect = (node: TabNode): Rect => {
    const subscribe = useCallback((onChange: () => void) => {
        // FlexLayout fires "resize" before storing the new rect, so defer the read until it is applied
        node.setEventListener("resize", () => queueMicrotask(onChange));
        return () => node.removeEventListener("resize");
    }, [node]);
    return useSyncExternalStore(subscribe, () => node.getRect());
};


/**
 * A value read from a tab node (name, component, ...), re-read after every finished model action.
 * `read` must return a primitive or a stable reference.
 */
export const useTabNodeValue = <T>(node: TabNode, read: (node: TabNode) => T): T => {
    const subscribe = useCallback((onChange: () => void) => {
        const listener = {
            onAfterAction: (action: Action) => {
                if (!action.isAdjusting()) {
                    onChange();
                }
            },
        };
        const model = node.getModel();
        model.addChangeListener(listener);
        return () => model.removeChangeListener(listener);
    }, [node]);
    return useSyncExternalStore(subscribe, () => read(node));
};
