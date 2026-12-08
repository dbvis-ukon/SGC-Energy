import React, {useMemo} from "react";
import {Button, Select, Typography} from "antd";

import {quarterLabel, useQuarterContext} from "../../../../../global-data-handler/QuarterContext.tsx";
import {useScopeActions} from "../../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {useMapCameraContext} from "../../../contexts/camera/MapCameraContextManager.tsx";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import {DataStatus} from "../../../../../global-data-handler/data-helper.ts";
import {useSidebarState} from "../SidebarStateContext.tsx";


/** Sidebar of the quarter overview: pick a quarter (searchable, quarters can overlap so the map alone isn't enough),
 *  the map flies to it, and only the explicit button enters it. */
const QuarterOverviewPanel: React.FC = () => {
    const {quarters, quarterLookup, quarterStatus, previewQuarterId, setPreviewQuarterId} = useQuarterContext();
    const {drillTo} = useScopeActions();
    const {flyToQuarter} = useMapCameraContext();
    const {t, tl} = useTranslationContext();
    const {sidebarCoversMap, setSidebarCollapsed} = useSidebarState();

    // picking a quarter only shows it on the map (MapCameraContextManager flies there), entering needs the button
    const options = useMemo(
        () => quarters
            .map(q => ({value: q.quarter_id, label: quarterLabel(q)}))
            .sort((a, b) => a.label.localeCompare(b.label)),
        [quarters],
    );

    const previewQuarter = previewQuarterId ? quarterLookup[previewQuarterId] : undefined;
    const canEnter = !!previewQuarter?.served;

    const enterQuarter = () => {
        if (!previewQuarterId || !canEnter) return;
        drillTo(ScopeLevel.ClusterOverview, previewQuarterId);
        flyToQuarter(previewQuarterId, {enter: true});
        // on phones the sidebar covers the map, close it so the quarter is visible (instead of the loading sidebar)
        if (sidebarCoversMap) setSidebarCollapsed(true);
    };

    return (
        <div>
            <Typography.Title level={5} style={{color: '#fff', marginBottom: 4}}>
                {t(tl.map.quarter_overview_title)}
            </Typography.Title>
            <div style={{fontSize: 13, color: '#ccc', marginBottom: 12}}>
                {t(tl.map.quarter_overview_hint)}
            </div>

            {quarterStatus === DataStatus.error && (
                <div style={{fontSize: 13, color: '#ff7875'}}>{t(tl.map.quarter_load_error)}</div>
            )}
            {quarterStatus === DataStatus.ready && quarters.length === 0 && (
                <div style={{fontSize: 13, color: '#ccc'}}>{t(tl.map.quarter_none_available)}</div>
            )}

            {quarters.length > 0 && (
                <>
                    <Select
                        showSearch
                        style={{width: '100%'}}
                        placeholder={t(tl.map.quarter_select_placeholder)}
                        value={previewQuarterId ?? undefined}
                        options={options}
                        optionFilterProp="label"
                        onChange={(quarterId: string) => setPreviewQuarterId(quarterId)}
                        // the sidebar sits at zIndex 3000 (above map popups), the list has to open above it
                        styles={{popup: {root: {zIndex: 3100}}}}
                    />

                    {/* same look as the scenario selector buttons (a selected one), see sidebar-styles.css */}
                    <Button
                        className="quarter-enter-btn"
                        block
                        style={{marginTop: 12}}
                        disabled={!canEnter}
                        onClick={enterQuarter}
                    >
                        {t(tl.map.quarter_enter_button)}
                    </Button>

                    {previewQuarter && !canEnter && (
                        <div className="quarter-notice">
                            {t(tl.map.quarter_not_served_hint)}
                        </div>
                    )}
                </>
            )}
        </div>
    );
};

export default QuarterOverviewPanel;
