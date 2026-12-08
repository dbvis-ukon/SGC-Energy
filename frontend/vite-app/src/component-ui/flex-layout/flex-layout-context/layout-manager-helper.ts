import {IJsonModel, IJsonTabNode, Model, Node, TabNode, TabSetNode} from "flexlayout-react";
import {INITIAL_TABS, LayoutTab} from "./layout-tabs.ts";


/**
 * Function to give a new, typed node to add to the model
 * @param newName
 * @param component
 */
export const createNewNode = (newName: string, component: LayoutTab): IJsonTabNode => {
    return {
        // define new node
        type: 'tab',
        name: newName,
        component: component
    };
}


/**
 * Finds the tab node rendering the given LayoutTab. Initial tabs are found by id directly,
 * dynamically added ones (random id) by their component type, first match wins.
 * @param layoutModel
 * @param tab
 */
export const findTabNode = (layoutModel: Model, tab: LayoutTab): TabNode | undefined => {
    const byId = layoutModel.getNodeById(tab);
    if (byId instanceof TabNode) {
        return byId;
    }

    let found: TabNode | undefined;
    layoutModel.visitNodes((node: Node) => {
        if (!found && node instanceof TabNode && node.getComponent() === tab) {
            found = node;
        }
    });
    return found;
}


/**
 * Function which returns the active tabset-node safely, meaning even if the flexlayout isn't in focus.
 * Falls back to the first tabset, which must exist for the model to be valid.
 * @param layoutModel
 */
export const getActiveTabsetSafe = (layoutModel: Model): TabSetNode | undefined => {
    return layoutModel.getActiveTabset() ?? layoutModel.getFirstTabSet();
}


/**
 * Builds the initial layout from INITIAL_TABS, with the tab names already translated
 * so the first paint doesn't show raw translation paths.
 * @param translate - resolves the tab title paths (the `t` of the translation context)
 */
export const buildInitialLayout = (translate: (path: typeof INITIAL_TABS[number]["title"]) => string): IJsonModel => ({
    global: {
        tabEnablePopout: false,
        tabSetMinWidth: 300,
        tabSetMinHeight: 300,
        tabEnableClose: false,
        tabEnableDrag: false,
        tabEnableRename: false,
        tabSetEnableDrop: false,
        tabSetEnableDrag: false,
        tabSetEnableMaximize: false,
        tabSetEnableClose: false,
    },
    layout: {
        type: "row",
        id: "#horizontal",
        children: [
            {
                type: "tabset",
                weight: 70,
                children: INITIAL_TABS.map(({tab, title}): IJsonTabNode => ({
                    type: "tab",
                    id: tab,
                    name: translate(title),
                    component: tab,
                })),
                "active": true
            }
        ],
    },
});
