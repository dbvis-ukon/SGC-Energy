import {Actions, IJsonModel, IJsonRowNode, IJsonTabNode, IJsonTabSetNode, Model, TabSetNode} from "flexlayout-react";


/**
 * Function to give a new, typed node to add to the model
 * @param newName
 * @param component
 */
export const createNewNode = (newName: string, component: string = "default"): IJsonTabNode => {
    return {
        // define new node
        type: 'tab',
        name: newName,
        component: component
    };
}


/**
 * Function to crawl through the tabs to find the Node with the matching ID (recursively)
 * @param root - The current starting point from which to traverse the subtrees.
 * @param id - The ID of the node to find.
 */
export const findNodeById = (root: IJsonRowNode | IJsonTabSetNode | IJsonTabNode, id: string): IJsonTabNode | null => {
    // Check if the current node is the one we're looking for
    if (root.id === id) {
        return root;
    }

    // If the current node has children, search them recursively
    if ('children' in root && root.children) {
        for (const child of root.children) {
            const found = findNodeById(child, id);
            if (found) {
                return found;
            }
        }
    }

    // Node not found in this subtree
    return null;
}


/**
 * Function which returns the active tabset-node safely, meaning even if the flexlayout isn't in focus.
 * Regularly this uses the built-in function but checks if that is invalid and otherwise returns the first tabset it finds.
 * @param layoutModel
 */
export const getActiveTabsetSafe = (layoutModel: Model): TabSetNode => {
    let activeTabset = layoutModel.getActiveTabset();
    if (!activeTabset) {
        // Find the first tabset in the model
        const firstTabsetID = (layoutModel.getFirstTabSet()).getId()
        //layoutModel.getRoot().getChildren().find(node => node.getType() === "tabset").getId();

        // set it as active, although this is async and won't be in time to do "getActiveTabset()" immediately after
        layoutModel.doAction(Actions.setActiveTabset(firstTabsetID));

        // so we just return the first found tabset, which must exist for the model to be valid.
        activeTabset = layoutModel.getNodeById(firstTabsetID) as TabSetNode;
    }
    return activeTabset
}


export const initialLayout: IJsonModel = {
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
                children: [
                    {
                        type: "tab",
                        id: "0",
                        name: "Home",
                        component: "home",
                    },
                    {
                        type: "tab",
                        id: "1",
                        name: "Sanierungsrechner",
                        component: "retrofit-calculator",
                    },
                    {
                        type: "tab",
                        id: "2",
                        name: "Szenarienkarte",
                        component: "map-scenario-vis",
                    },
                    {
                        type: "tab",
                        id: "3",
                        name: "Impressum",
                        component: "imprint",
                    },
                    {
                        type: "tab",
                        id: "4",
                        name: "Datenschutzerklärung",
                        component: "privacy-policy",
                    },
                    // {
                    //     type: "tab",
                    //     id: "-1"
                    //     name: "Debug Component",
                    //     component: "debug",
                    // },
                    // {
                    //     type: "tab",
                    //     id: "-2"
                    //     name: "Inspektor Karte",
                    //     component: "map-inspector-vis",
                    // },
                ],
                "active": true
            }
        ],
    },
};


