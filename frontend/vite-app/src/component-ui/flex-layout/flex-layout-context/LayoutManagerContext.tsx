import React, {useCallback, useEffect, useMemo, useRef, useState} from "react";
import {Actions, DockLocation, IJsonTabNode, ILayoutApi, Model, ModelChangeListener, TabNode} from "flexlayout-react";
import {buildInitialLayout, createNewNode, findTabNode, getActiveTabsetSafe} from "./layout-manager-helper.ts";
import {ILayoutContext, LayoutManagerContext} from "./layout-hooks.ts";
import {INITIAL_TABS, LayoutTab} from "./layout-tabs.ts";
import {useTranslationContext} from "../../../translation-handler/translation-context.tsx";


export const LayoutProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {

    const {t} = useTranslationContext();

    // load the initial layout once, FlexLayout mutates the model in place so no setter is needed
    const [currLayoutModel] = useState(() => Model.fromJson(buildInitialLayout(t)));

    // handle to the rendered <Layout>, needed to force the factory to run again (see changeTabComponent)
    const layoutRef = useRef<ILayoutApi | null>(null);


    // persistence entry point, fires for library actions and our own doAction calls alike
    useEffect(() => {
        const listener: ModelChangeListener = {
            onAfterAction: (action) => {
                if (action.isAdjusting()) {
                    return;
                }
                // localStorage.setItem('layoutModel', JSON.stringify(currLayoutModel.toJson()));
            },
        };
        currLayoutModel.addChangeListener(listener);
        return () => currLayoutModel.removeChangeListener(listener);
    }, [currLayoutModel]);


    /**
     * Function to change the name of the component/node
     * @param nodeId - The ID of the node to update.
     * @param newName - The new name to apply.
     */
    const changeName = useCallback((nodeId: string, newName: string): void => {
        if (!currLayoutModel.getNodeById(nodeId)) {
            console.error(`Failed to rename node with id ${nodeId}. Node not found.`);
            return;
        }
        currLayoutModel.doAction(Actions.renameTab(nodeId, newName));
    }, [currLayoutModel]);


    // keep the titles of the initial tabs in sync with the locale
    useEffect(() => {
        INITIAL_TABS.forEach(({tab, title}) => changeName(tab, t(title)));
    }, [t, changeName]);


    /**
     * Function to add a new tab to the active TabSet (safely).
     * Enables new components to be added to the layout.
     * @param newName - The new name to apply.
     * @param newType - The new component type to render, described by the factory.
     * @returns {string} - The ID of the newly added tab.
     */
    const addTabToActiveTabSet = useCallback((newName: string, newType: LayoutTab): string => {
        const activeTabset = getActiveTabsetSafe(currLayoutModel);
        if (!activeTabset) {
            console.error("No TabSet found. Cannot add a new tab. Maybe the model is broken");
            return "";
        }

        const newNode: IJsonTabNode = createNewNode(newName, newType);

        // addTab returns the added node
        const result = currLayoutModel.doAction(
            Actions.addTab(
                newNode,                   // New node configuration
                activeTabset.getId(),      // TabSet ID
                DockLocation.CENTER,       // Dock location, not used but necessary
                -1                         // Add to the end of the TabSet
            )
        );

        const newTabId = (result as TabNode | undefined)?.getId();
        if (!newTabId) {
            console.error("Tab was added, but could not retrieve the new tab ID.");
        }
        return newTabId ?? "";
    }, [currLayoutModel]);


    /**
     * Function to change the rendered component (type) of a specific node.
     * @param nodeId - The ID of the node to update.
     * @param newType - The new component type to render, described by the factory.
     */
    const changeTabComponent = useCallback((nodeId: string, newType: LayoutTab): void => {
        if (!currLayoutModel.getNodeById(nodeId)) {
            console.error(`Failed to change component type on node ${nodeId}. Node not found.`);
            return;
        }
        currLayoutModel.doAction(Actions.updateNodeAttributes(nodeId, {component: newType}));
        // model actions only redraw the layout chrome, so the factory has to run again for the new type
        layoutRef.current?.redraw();
    }, [currLayoutModel]);


    /**
     * Function to bring the tab rendering the given LayoutTab to the front.
     * @param tab - The tab to switch to.
     */
    const switchToTab = useCallback((tab: LayoutTab): void => {
        const node = findTabNode(currLayoutModel, tab);
        if (!node) {
            console.error(`Failed to find a tab for ${tab}. Couldn't switch.`);
            return;
        }
        currLayoutModel.doAction(Actions.selectTab(node.getId()));
    }, [currLayoutModel]);


    const contextValue: ILayoutContext = useMemo(() => ({
        currLayoutModel,
        layoutRef,
        addTabToActiveTabSet,
        changeName,
        changeTabComponent,
        switchToTab,
    }), [currLayoutModel, addTabToActiveTabSet, changeName, changeTabComponent, switchToTab]);

    return (
        <LayoutManagerContext.Provider value={contextValue}>
            {children}
        </LayoutManagerContext.Provider>
    );
};
