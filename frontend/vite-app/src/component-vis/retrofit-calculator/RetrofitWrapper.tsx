import React, {useLayoutEffect, useEffect, useMemo, useRef, useState} from "react";
import RetrofitSelector from "./RetrofitSelector.tsx";
import {SelectOption} from "../../component-ui/ui-helper/types.ts";
import {Button, Empty, notification, Select, Typography} from 'antd';
import {UndoOutlined} from "@ant-design/icons";
import {
    CleanRetrofitOutput,
    InputHouseDataResponse,
    MeasureCatalogResponse,
    RebuildHouseOptions,
    RetrofitCostsUserParameters,
    RetrofitDataResponse,
} from "../../api-handler/optimization-data-types.ts";
import RetrofitSolutionViewer from "./RetrofitSolutionViewer.tsx";
import {
    getCustomRetrofitSolution,
    getMeasureCatalog,
    getRetrofitCostParameters,
    rebuildRetrofitHouse
} from "../../api-handler/optimization-data-requests.ts";
import {formatAddress, sortByAddress} from "../helper/display-helper.ts";
import {CleanBuildingDataTransportType} from "../../api-handler/backend-data-types.ts";
import RetrofitSidebar, {COLLAPSED_SIDEBAR_WIDTH} from "./RetrofitSidebar.tsx";
import {useRetrofitDataContext} from "../../global-data-handler/RetrofitDataContext.tsx";
import {quarterLabel, useQuarterContext} from "../../global-data-handler/QuarterContext.tsx";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";
import {DataStatus} from "../../global-data-handler/data-helper.ts";
import {useScopeState} from "../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {buildingIdOf, quarterIdOf} from "../../global-data-handler/semantic-scope/scope-levels.ts";

export interface RetrofitReference {
    house: InputHouseDataResponse
    usual: RetrofitDataResponse
    advanced: RetrofitDataResponse
}

const RetrofitWrapper: React.FC = () => {

    const {scope} = useScopeState()

    // per quarter: follows the map's quarter, switchable here (see RetrofitDataContext)
    const {
        retrofitHouses, retrofitMeasuresUsual, retrofitMeasuresAdvanced, retrofitDataStatus,
        buildings, retrofitQuarterId, setRetrofitQuarterId, followsMap,
    } = useRetrofitDataContext();
    const {quarters} = useQuarterContext();

    // only quarters with stored opt data have retrofit houses
    const quarterOptions = useMemo(
        () => quarters.filter(q => q.served)
            .map(q => ({value: q.quarter_id, label: quarterLabel(q)}))
            .sort((a, b) => a.label.localeCompare(b.label)),
        [quarters],
    );
    const {t, tl, numberFormatHelper} = useTranslationContext()

    // Display label of a building from its address.
    const buildingLabel = (building: CleanBuildingDataTransportType): string =>
        formatAddress(building.meta.address, t(tl.retroFitSelector.no_address), t(tl.retroFitSelector.extra_building));

    const [houseLookup, setHouseLookup] = useState<Map<string, InputHouseDataResponse>>();
    const [measuresLookup, setMeasuresLookup] = useState<Map<string, RetrofitDataResponse>>();
    const [measuresLookupUsual, setMeasuresLookupUsual] = useState<Map<string, RetrofitDataResponse>>();
    const [customReference, setCustomReference] = useState<RetrofitReference>();
    const [rebuildOptions, setRebuildOptions] = useState<RebuildHouseOptions>({});
    const [currHouseOptions, setCurrHouseOptions] = useState<SelectOption[]>([])
    const [selectedHouseOption, setSelectedHouseOption] = useState<SelectOption>();

    const [costParams, setCostParams] = useState<RetrofitCostsUserParameters>();
    const [defaultCostParams, setDefaultCostParams] = useState<RetrofitCostsUserParameters>();
    const [measureCatalog, setMeasureCatalog] = useState<MeasureCatalogResponse>();

    const [currSolution, setCurrSolution] = useState<CleanRetrofitOutput>();
    const [loadingSolution, setLoadingSolution] = useState<boolean>(false);
    const [settingCustomValues, setSettingCustomValues] = useState<boolean>(false);

    useEffect(() => {
        getRetrofitCostParameters().then(params => {
            setCostParams(params);
            setDefaultCostParams(params);
        }).catch(console.error);
        getMeasureCatalog().then(setMeasureCatalog).catch(console.error);
    }, []);

    useEffect(() => {
        if (retrofitDataStatus !== DataStatus.ready || retrofitHouses.length === 0 || retrofitMeasuresAdvanced.length === 0 || retrofitMeasuresUsual.length === 0) {
            return
        }

        const houseBuildings = retrofitHouses
            .map(house => buildings[String(house.id)])
            .filter((building): building is CleanBuildingDataTransportType => building !== undefined);
        const houseOptions: SelectOption[] = sortByAddress(houseBuildings, building => building.meta.address)
            .map(building => ({value: String(building.id), label: buildingLabel(building)}))
        houseOptions.push({value: "-1", label: t(tl.retroFitSelector.custom_select), disabled: true})

        const houseLookup = new Map<string, InputHouseDataResponse>(
            retrofitHouses.map(h => [String(h.id), h])
        );
        // key "-1" doesn't get an entry here, we create that on the fly from an existing entry

        const measuresLookup = new Map<string, RetrofitDataResponse>(
            retrofitMeasuresAdvanced.map(m => [String(m.id), m])
        );

        const measuresLookupUsual = new Map<string, RetrofitDataResponse>(
            retrofitMeasuresUsual.map(m => [String(m.id), m])
        );

        setHouseLookup(houseLookup);
        setMeasuresLookup(measuresLookup);
        setMeasuresLookupUsual(measuresLookupUsual);
        setCurrHouseOptions(houseOptions);
        // buildings may load later, keep the current selection then
        setSelectedHouseOption(prev => prev ?? houseOptions[4]);

    }, [retrofitDataStatus, retrofitHouses, retrofitMeasuresAdvanced, retrofitMeasuresUsual, buildings]);

    // another quarter has other houses: drop the selection and everything built on it, the effect above picks anew.
    // Only on a real change: on mount the data may already be there and the effect above wouldn't run again.
    const prevQuarterRef = useRef(retrofitQuarterId);
    useEffect(() => {
        if (prevQuarterRef.current === retrofitQuarterId) return;
        prevQuarterRef.current = retrofitQuarterId;
        setSelectedHouseOption(undefined);
        setCurrHouseOptions([]);
        setHouseLookup(undefined);
        setMeasuresLookup(undefined);
        setMeasuresLookupUsual(undefined);
        setCustomReference(undefined);
        setRebuildOptions({});
        setCurrSolution(undefined);
    }, [retrofitQuarterId]);

    // Generic deep-set utility — works for any nesting depth
    function setNestedValue<T extends object>(obj: T, path: string, value: unknown): T {
        const keys = path.split(".");
        const cloned = structuredClone(obj); // deep clone, no mutation of original

        let cursor: Record<string, unknown> = cloned as Record<string, unknown>;
        for (let i = 0; i < keys.length - 1; i++) {
            cursor = cursor[keys[i]] as Record<string, unknown>;
        }
        cursor[keys[keys.length - 1]] = value;

        return cloned;
    }

    // Returns the unedited start data of a real house.
    const getStartReference = (key: string): RetrofitReference | undefined => {
        const house = houseLookup?.get(key);
        const usual = measuresLookupUsual?.get(key);
        const advanced = measuresLookup?.get(key);
        return house && usual && advanced ? {house, usual, advanced} : undefined;
    }

    const enterCustomMode = (currHouseId: string) => {
        if (currHouseId === "-1") return;

        setCustomReference((prev: RetrofitReference | undefined) => prev ?? getStartReference(currHouseId));

        setHouseLookup(prev => {
            if (!prev || prev.has("-1")) return prev;
            const base = prev.get(currHouseId);
            if (!base) return prev;
            const next = new Map(prev);
            next.set("-1", structuredClone(base));
            return next;
        });

        setMeasuresLookup((prev: Map<string, RetrofitDataResponse> | undefined) => {
            if (!prev || prev.has("-1")) return prev;
            const base = prev.get(currHouseId);
            if (!base) return prev;
            const next = new Map(prev);
            next.set("-1", structuredClone(base));
            return next;
        });

        setSelectedHouseOption({value: "-1", label: t(tl.retroFitSelector.custom_select), disabled: false});
    }

    const handleCustomHouseChange = (path: string, value: unknown) => {
        const currHouseId = selectedHouseOption?.value ?? "";
        enterCustomMode(currHouseId);

        setHouseLookup(prev => {
            if (!prev) return prev;
            const base = prev.get("-1") ?? prev.get(currHouseId);
            if (!base) return prev;
            let updated = setNestedValue(base, path, value);
            if (path === "n_f") updated = {...updated, part_storeys: {}};
            const next = new Map(prev);
            next.set("-1", updated);
            return next;
        });

        setCurrSolution(undefined)
    }

    const handleCostParamChange = (key: keyof RetrofitCostsUserParameters, value: number) => {
        setCostParams(prev => prev ? {...prev, [key]: value} : prev);
        setCurrSolution(undefined);
    }

    const handleResetCostParams = () => {
        if (defaultCostParams) {
            setCostParams({...defaultCostParams});
            setCurrSolution(undefined);
        }
    }

    const handleCustomMeasureChange = (path: string, value: unknown) => {
        const currHouseId = selectedHouseOption?.value ?? "";
        enterCustomMode(currHouseId);

        setMeasuresLookup((prev: Map<string, RetrofitDataResponse> | undefined) => {
            if (!prev) return prev;
            const base = prev.get("-1") ?? prev.get(currHouseId);
            if (!base) return prev;
            const updated = setNestedValue(base, path, value);
            const next = new Map(prev);
            next.set("-1", updated);
            return next;
        });

        setCurrSolution(undefined)
    }

    // Rebuilds the house for a TABULA class / rebuild options and switches to custom mode.
    const handleRebuild = async (iwuSize: string, iwuAge: string, changedOptions: RebuildHouseOptions = {}) => {
        const baseId = houseLookup?.get(selectedHouseOption?.value ?? "")?.id;
        if (baseId == undefined || retrofitQuarterId == null) return;

        const options = {...rebuildOptions, ...changedOptions};
        try {
            const {house, measures_usual, measures_advanced} =
                await rebuildRetrofitHouse(retrofitQuarterId, baseId, iwuSize, iwuAge, options);

            setRebuildOptions(options);
            setCustomReference({house, usual: measures_usual, advanced: measures_advanced});
            setHouseLookup((prev: Map<string, InputHouseDataResponse> | undefined) =>
                prev && new Map(prev).set("-1", structuredClone(house)));
            setMeasuresLookup((prev: Map<string, RetrofitDataResponse> | undefined) =>
                prev && new Map(prev).set("-1", structuredClone(measures_advanced)));
            setSelectedHouseOption({value: "-1", label: t(tl.retroFitSelector.custom_select), disabled: false});
            setCurrSolution(undefined);
        } catch (err) {
            console.error("[Retrofit] Error rebuilding house:", err);
            notification.error({
                message: t(tl.retroFitResult.retrofit_error),
                description: err instanceof Error ? err.message : String(err),
            });
        }
    }


    // takes houseKey directly, avoiding a stale-state read right after setSelectedHouseOption
    const calculateFor = async (houseKey: string) => {
        try {
            setSettingCustomValues(false)
            setLoadingSolution(true);
            setCurrSolution(undefined)

            // always use custom endpoint so cost_params are respected for all house selections
            if (houseLookup == undefined) {
                throw new Error("houseLookup required")
            }
            if (measuresLookup == undefined) {
                throw new Error("measuresLookup required")
            }
            if (costParams == undefined) {
                throw new Error("costParams required")
            }
            if (retrofitQuarterId == null) {
                throw new Error("quarter required")
            }

            const currHouse = houseLookup.get(houseKey)
            if (!currHouse) {
                throw new Error("No house data found")
            }
            const currMeasures = measuresLookup.get(houseKey)
            if (!currMeasures) {
                throw new Error("No measures data found")
            }

            // currHouse.id is always a real house id (never -1), even in custom mode
            const response = await getCustomRetrofitSolution(retrofitQuarterId, currHouse.id, currHouse, currMeasures, costParams);

            setCurrSolution(response.result)
            scrollToTargetRef.current = true;

        } catch (err) {
            console.error("[Retrofit] Error calculating/loading data:", err);
            notification.error({
                message: t(tl.retroFitResult.retrofit_error),
                description: err instanceof Error ? err.message : String(err),
            });
        } finally {
            setLoadingSolution(false);
        }
    }

    // after a calculation: bring the target state into view, but only where the building overview
    // doesn't fit on screen (phones), on desktop the whole card is visible anyway
    const scrollRef = useRef<HTMLDivElement>(null);
    const scrollToTargetRef = useRef(false);
    useEffect(() => {
        if (!currSolution || !scrollToTargetRef.current) return;
        scrollToTargetRef.current = false;
        let tries = 0;
        let raf = 0;
        const tryScroll = () => {
            const container = scrollRef.current;
            const card = container?.querySelector('.retrofit-overview-card');
            const target = container?.querySelector('.retrofit-portrait-new');
            if (!container || !card || !target) {
                if (tries++ < 30) raf = requestAnimationFrame(tryScroll);
                return;
            }
            const view = container.getBoundingClientRect();
            const cardRect = card.getBoundingClientRect();
            if (cardRect.top >= view.top && cardRect.bottom <= view.bottom) return; // fully visible
            const offset = target.getBoundingClientRect().top - view.top - 12;
            container.scrollTo({top: container.scrollTop + offset, behavior: 'smooth'});
        };
        raf = requestAnimationFrame(tryScroll);
        return () => cancelAnimationFrame(raf);
    }, [currSolution]);

    const handleCalculate = () => {
        calculateFor(selectedHouseOption?.value ?? "");
    }

    useEffect(() => {
        if (selectedHouseOption == undefined || houseLookup == undefined) return;
        if (parseInt(String(selectedHouseOption.value)) === -1) {
            setSettingCustomValues(true)
        } else {
            setHouseLookup(prev => {
                if (!prev?.has("-1")) return prev;
                const next = new Map(prev);
                next.delete("-1");
                return next;
            });
            setMeasuresLookup((prev: Map<string, RetrofitDataResponse> | undefined) => {
                if (!prev?.has("-1")) return prev;
                const next = new Map(prev);
                next.delete("-1");
                return next;
            });
            setCustomReference(undefined);
            setRebuildOptions({});
            setCurrSolution(undefined)
        }
    }, [selectedHouseOption]);

    const scopeBuildingId = buildingIdOf(scope);
    const scopeQuarterId = quarterIdOf(scope);

    // follows the map selection, not houseLookup, so edits aren't reset (only while showing the map's quarter)
    useEffect(() => {
        if (!followsMap || scopeBuildingId == null || retrofitHouses.length === 0) return;

        const house = retrofitHouses.find(h => String(h.id) === scopeBuildingId);
        const building = buildings[scopeBuildingId];
        if (!house || !building) {
            console.error(`[Retrofit] No house or building found for id ${scopeBuildingId}`);
            return;
        }

        setSelectedHouseOption({value: scopeBuildingId, label: buildingLabel(building)});

    }, [followsMap, scopeBuildingId, retrofitHouses, buildings]);


    ///////////////////////////////////////////////////////////////////////////////
    // UI states:
    const SIDEBAR_WIDTH = 300;
    // wide enough that the open sidebar leaves most of the page visible: no dimming behind it
    const CONTENT_MIN_BESIDE_SIDEBAR = 760;
    // page column max width (.retrofit-wrapper); with a gutter for the strip on both sides it stays centered
    const PAGE_MAX_WIDTH = 1000;
    // narrow phones: leave a sliver of the page visible, so it's clear the sidebar lies on top
    const SIDEBAR_EDGE_GAP = 40;

    const layoutRef = useRef<HTMLDivElement>(null);
    const [layoutWidth, setLayoutWidth] = useState(0);
    useLayoutEffect(() => {
        const el = layoutRef.current;
        if (!el) return;
        setLayoutWidth(el.clientWidth);
        const observer = new ResizeObserver(([entry]) => setLayoutWidth(entry.contentRect.width));
        observer.observe(el);
        return () => observer.disconnect();
    }, []);

    // The sidebar always lies over the page (like the scenario map's), the page never shifts, and it
    // starts collapsed everywhere. Narrow screens: it opens as a drawer over a dimmed page
    const sidebarOverlays = layoutWidth < SIDEBAR_WIDTH + CONTENT_MIN_BESIDE_SIDEBAR;
    const sidebarWidth = Math.max(0, Math.min(SIDEBAR_WIDTH, layoutWidth - SIDEBAR_EDGE_GAP));
    const [sidebarCollapsed, setSidebarCollapsed] = useState(true);
    // Wide: the gutter beside the page column already clears the strip, no padding, so the column stays
    // centered like on the landing page (same position over the background). Narrow: clear the strip.
    const pageClearsStrip = layoutWidth >= PAGE_MAX_WIDTH + 2 * COLLAPSED_SIDEBAR_WIDTH;

    // sidebar calculate: the sidebar closes again, so the results aren't covered
    const handleSidebarCalculate = () => {
        setSidebarCollapsed(true);
        handleCalculate();
    }

    const currHouse = selectedHouseOption ? houseLookup?.get(String(selectedHouseOption.value)) : undefined;
    const currMeasures = selectedHouseOption ? measuresLookup?.get(String(selectedHouseOption.value)) : undefined;
    const currReference = selectedHouseOption?.value === "-1"
        ? customReference
        : selectedHouseOption && getStartReference(String(selectedHouseOption.value));
    const selectorReady = !!(houseLookup && selectedHouseOption && measuresLookup && currReference && costParams && defaultCostParams && measureCatalog);


    return (
        // fills the tab and never scrolls itself, the page scrolls in its own layer below the sidebar
        <div className="retrofit-layout" ref={layoutRef}>
            <div
                ref={scrollRef}
                className="retrofit-scroll"
                // keep the page clear of the collapsed strip; the open sidebar lies on top
                style={{paddingLeft: pageClearsStrip ? 0 : COLLAPSED_SIDEBAR_WIDTH}}
            >
                <div className="retrofit-page-wrapper">
                    <div className="retrofit-wrapper">
                        <div className="retrofit-content">
                            <h1 className="title" style={{marginTop: "0.5em"}}>
                                {t(tl.retroFitSelector.title)}
                            </h1>
                            <p className="subtitle"></p>

                            {/* selection card: quarter + building + calculate, same card look as the results below.
                                One row on wide screens, stacked on narrow ones (container query in retrofit.css) */}
                            <div className="retrofit-viewer-padding">
                                <div className="card solution retrofit-selection">
                                    <div className="retrofit-selection-grid">
                                        {/* quarter of the calculator: the map's one, switchable here */}
                                        <div className="field-group retrofit-selection-field">
                                            <label htmlFor="retrofit-quarter-select">
                                                {t(tl.retroFitSelector.sel_quarter)}
                                            </label>
                                            <Select
                                                id="retrofit-quarter-select"
                                                size="large"
                                                value={retrofitQuarterId ?? undefined}
                                                options={quarterOptions}
                                                onChange={(quarterId: string) => setRetrofitQuarterId(quarterId)}
                                                showSearch={{optionFilterProp: 'label'}}
                                                popupMatchSelectWidth={false}
                                            />
                                        </div>

                                        <div className="field-group retrofit-selection-field">
                                            <label htmlFor="retrofit-building-select">
                                                {t(tl.retroFitSelector.sel_build)}
                                            </label>
                                            <Select
                                                id="retrofit-building-select"
                                                size="large"
                                                value={selectedHouseOption}
                                                options={currHouseOptions}
                                                onChange={(_, newOption) => setSelectedHouseOption(newOption as SelectOption)}
                                                placeholder={t(tl.retroFitSelector.sel_address)}
                                                showSearch={{
                                                    optionFilterProp: 'label',
                                                    filterOption: (input, option) =>
                                                        String(option?.label ?? "").toLowerCase().includes(input.toLowerCase())
                                                }}
                                                labelRender={({label, value}) =>
                                                    parseInt(String(value)) === -1 ? (
                                                        <span className="retrofit-custom-option">
                                                            {t(tl.retroFitSelector.custom_select)}
                                                        </span>
                                                    ) : label
                                                }
                                                optionRender={({label, value}) =>
                                                    parseInt(String(value)) === -1 ? (
                                                        <span className="retrofit-custom-option">
                                                            {t(tl.retroFitSelector.custom_select)}
                                                        </span>
                                                    ) : label
                                                }
                                                popupMatchSelectWidth={false}
                                            />
                                        </div>

                                        <Button
                                            className="retrofit-selection-calc"
                                            type="primary"
                                            size="large"
                                            onClick={handleCalculate}
                                            disabled={loadingSolution}
                                            loading={loadingSolution}
                                        >
                                            {t(tl.retroFitSelector.btn_calc)}
                                        </Button>
                                    </div>

                                    {/* details below the row: hints, the "based on" note and the building's key facts */}
                                    <div className="retrofit-selection-notes">
                                        {!followsMap && retrofitQuarterId !== null && scopeQuarterId !== null && (
                                            <Typography.Text type="secondary">
                                                {t(tl.retroFitSelector.quarter_differs_from_map)}
                                            </Typography.Text>
                                        )}
                                        {selectedHouseOption?.value === "-1" && houseLookup && (() => {
                                            const baseId = String(houseLookup.get("-1")?.id);
                                            const baseName = currHouseOptions.find(o => o.value === baseId)?.label;
                                            return baseName ? (
                                                <Typography.Text type="secondary">
                                                    {t(tl.retroFitSelector.custom_based_on)}{baseName}
                                                    {/* the selectedHouseOption effect drops all custom state */}
                                                    <Button type="link" size="small" icon={<UndoOutlined/>}
                                                            onClick={() => setSelectedHouseOption({value: baseId, label: baseName})}>
                                                        {t(tl.retroFitSelector.reset_costs)}
                                                    </Button>
                                                </Typography.Text>
                                            ) : null;
                                        })()}
                                        {currHouse && (
                                            <Typography.Text type="secondary">
                                                {[
                                                    tl.buildingType[currHouse.iwu_size as keyof typeof tl.buildingType]
                                                    && t(tl.buildingType[currHouse.iwu_size as keyof typeof tl.buildingType]),
                                                    tl.buildingAgeClass[currHouse.iwu_age as keyof typeof tl.buildingAgeClass]
                                                    && t(tl.buildingAgeClass[currHouse.iwu_age as keyof typeof tl.buildingAgeClass]),
                                                    currHouse.A_living != undefined
                                                    && `${numberFormatHelper(currHouse.A_living, 0)} ${t(tl.units.sqm)} ${t(tl.retroFitSelector.floor_space)}`,
                                                ].filter(Boolean).join("  ·  ")}
                                            </Typography.Text>
                                        )}
                                    </div>
                                </div>
                            </div>
                            <div>
                                {/* Main content: selector left, solution center */}
                                {houseLookup && selectedHouseOption ? (
                                    <RetrofitSolutionViewer
                                        currSolution={currSolution}
                                        currHouse={currHouse}
                                        currMeasures={currMeasures}
                                        measureCatalog={measureCatalog}
                                        settingCustomValues={settingCustomValues}
                                        loadingSolution={loadingSolution}
                                    />
                                ) : (
                                    <Empty image={Empty.PRESENTED_IMAGE_SIMPLE}/>
                                )}
                            </div>

                        </div>
                    </div>
                </div>
            </div>

            {/* drawer mode: tapping the page closes the sidebar */}
            {sidebarOverlays && !sidebarCollapsed && (
                <div className="retrofit-sidebar-backdrop" onClick={() => setSidebarCollapsed(true)}/>
            )}

            <RetrofitSidebar
                width={sidebarWidth}
                collapsed={sidebarCollapsed}
                setCollapsed={setSidebarCollapsed}
                footer={selectorReady && (
                    <Button
                        type="primary"
                        size="large"
                        block
                        onClick={handleSidebarCalculate}
                        disabled={loadingSolution}
                        loading={loadingSolution}
                    >
                        {t(tl.retroFitSelector.btn_calc)}
                    </Button>
                )}
            >
                {houseLookup && selectedHouseOption && measuresLookup && currReference && costParams && defaultCostParams && measureCatalog && (
                    <RetrofitSelector
                        houseLookup={houseLookup}
                        measuresLookup={measuresLookup}
                        reference={currReference}
                        measureCatalog={measureCatalog}
                        selectedHouseOption={selectedHouseOption}
                        handleCustomHouseChange={handleCustomHouseChange}
                        handleCustomMeasureChange={handleCustomMeasureChange}
                        handleRebuild={handleRebuild}
                        costParams={costParams}
                        defaultCostParams={defaultCostParams}
                        handleCostParamChange={handleCostParamChange}
                        handleResetCostParams={handleResetCostParams}
                    />
                )}
            </RetrofitSidebar>
        </div>
    )
};


export default RetrofitWrapper;