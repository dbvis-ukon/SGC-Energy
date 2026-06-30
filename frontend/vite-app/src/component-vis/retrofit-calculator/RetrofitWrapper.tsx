import {TabNode} from "flexlayout-react";
import React, {useEffect, useRef, useState} from "react";
import {useLayout} from "../../component-ui/flex-layout/flex-layout-context/LayoutManagerContext.tsx";
import {useDataContext} from "../../data-handler-context/data-context.tsx";
import RetrofitSelector from "./RetrofitSelector.tsx";
import {SelectOption} from "../../component-ui/ui-helper/types.ts";
import {MenuUnfoldOutlined, MenuFoldOutlined} from '@ant-design/icons';
import {Layout, Button, Select, Typography, Empty} from 'antd';
const { Content } = Layout;
import {
    InputHouseDataResponse,
    RetrofitCostsUserParameters,
    RetrofitDataResponse,
    CleanRetrofitCostType,
} from "../../api-handler/optimization-data-types.ts";
import RetrofitSolutionViewer from "./RetrofitSolutionViewer.tsx";
import {useTranslationContext} from "../../translation-handler-context/translation-context.tsx";
import {sortByAddressName} from "../helper/display-helper.ts";
import RetrofitSelectorWrapper from "./RetrofitSelectorWrapper.tsx";
import RetrofitSolutionDrawerHandle from "./RetrofitSolutionDrawerInteractions.tsx";

interface RetrofitWrapperProps {
    currNode: TabNode;
}

const RetrofitWrapper: React.FC<RetrofitWrapperProps> = ({currNode}: RetrofitWrapperProps) => {

    const { changeName } = useLayout();
    const { retrofitHouses, retrofitMeasuresUsual, retrofitMeasuresAdvanced, isReady } = useDataContext();
    const { t, tl } = useTranslationContext()

    const [houseLookup, setHouseLookup] = useState<Map<string, InputHouseDataResponse>>();
    const [measuresLookup, setMeasuresLookup] = useState<Map<string, RetrofitDataResponse>>();
    const [measuresLookupUsual, setMeasuresLookupUsual] = useState<Map<string, RetrofitDataResponse>>();
    const [currHouseOptions, setCurrHouseOptions] = useState<SelectOption[]>([])
    const [selectedHouseOption, setSelectedHouseOption] = useState<SelectOption>();

    const [costParams, setCostParams] = useState<RetrofitCostsUserParameters>();
    const [defaultCostParams, /*setDefaultCostParams*/] = useState<RetrofitCostsUserParameters>();

    const [currSolution, setCurrSolution] = useState<CleanRetrofitCostType>();
    const [loadingSolution, setLoadingSolution] = useState<boolean>(true);
    const [settingCustomValues, setSettingCustomValues] = useState<boolean>(false);

    const layoutRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        changeName(currNode.getId(), t(tl.retroFitSelector.short_title));
    }, [t]);

    useEffect(() => {
        // getRetrofitCostParameters().then(params => {
        //     setCostParams(params);
        //     setDefaultCostParams(params);
        // }).catch(console.error);
    }, []);

    useEffect(() => {
        if (!isReady || retrofitHouses.length === 0 || retrofitMeasuresAdvanced.length === 0 || retrofitMeasuresUsual.length === 0) {
            return
        }

        const houseOptions: SelectOption[] = sortByAddressName(retrofitHouses)
            .map(house => {
                return {value: String(house.id), label: house.name}
        })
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
        setSelectedHouseOption(houseOptions[4]);

    }, [isReady, retrofitHouses, retrofitMeasuresAdvanced, retrofitMeasuresUsual]);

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

    const enterCustomMode = (currHouseId: string) => {
        if (currHouseId === "-1") return;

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

        setSelectedHouseOption({ value: "-1", label: t(tl.retroFitSelector.custom_select), disabled: false });
    }

    const handleCustomHouseChange = (path: string, value: unknown) => {
        const currHouseId = selectedHouseOption?.value ?? "";
        enterCustomMode(currHouseId);

        setHouseLookup(prev => {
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

    const handleCostParamChange = (key: keyof RetrofitCostsUserParameters, value: number) => {
        setCostParams(prev => prev ? { ...prev, [key]: value } : prev);
        setCurrSolution(undefined);
    }

    const handleResetCostParams = () => {
        if (defaultCostParams) {
            setCostParams({ ...defaultCostParams });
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


    const handleCalculate = () => {
        (async () => {
            try {
                setSettingCustomValues(false)
                setLoadingSolution(true);
                setCurrSolution(undefined)

                // always use custom endpoint so cost_params are respected for all house selections
                const currHouseKey = selectedHouseOption?.value ?? ""
                if (houseLookup == undefined) {throw new Error("houseLookup required")}
                if (measuresLookup == undefined) {throw new Error("measuresLookup required")}
                if (costParams == undefined) {throw new Error("costParams required")}

                const currHouse = houseLookup.get(currHouseKey)
                if (!currHouse) {throw new Error("No house data found")}
                const currMeasures = measuresLookup.get(currHouseKey)
                if (!currMeasures) {throw new Error("No measures data found")}

                // currHouse.id is always a real house id (never -1), even in custom mode
                //const response = await getCustomRetrofitSolution(currHouse.id, currHouse, currMeasures, costParams);

                //setCurrSolution(response.result)
                //setLoadingSolution(false);

            } catch (err) {
                console.error("[Retrofit] Error calculating/loading data:", err);
            }
        })(); // define function and call it immediately
    }

    useEffect(() => {
        if (selectedHouseOption == undefined || houseLookup == undefined) return;
        if (parseInt(String(selectedHouseOption.value)) === -1 ) {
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
            setCurrSolution(undefined)
        }
    }, [selectedHouseOption]);


    ///////////////////////////////////////////////////////////////////////////////
    // UI states:
    const SIDEBAR_WIDTH = 260;
    const [openDrawer, setOpenDrawer] = useState<boolean>(false);
    const [useSider, setUseSider] = useState<boolean>(false);


    return (
        <Layout ref={layoutRef} style={{ minHeight: '100vh', position: 'relative' }}>
            <RetrofitSelectorWrapper
                width={SIDEBAR_WIDTH}
                openDrawer={openDrawer}
                setOpenDrawer={setOpenDrawer}
                setUseSider={setUseSider}
            >
                {houseLookup && selectedHouseOption && measuresLookup && measuresLookupUsual && costParams && defaultCostParams ? (
                    <RetrofitSelector
                        houseLookup={houseLookup}
                        measuresLookup={measuresLookup}
                        measuresLookupUsual={measuresLookupUsual}
                        selectedHouseOption={selectedHouseOption}
                        handleCustomHouseChange={handleCustomHouseChange}
                        handleCustomMeasureChange={handleCustomMeasureChange}
                        costParams={costParams}
                        defaultCostParams={defaultCostParams}
                        handleCostParamChange={handleCostParamChange}
                        handleResetCostParams={handleResetCostParams}
                        minWidth={SIDEBAR_WIDTH}
                    />
                ) : (
                    <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} />
                )}

            </RetrofitSelectorWrapper>
            <Content style={{
                padding: '24px',
                overflow: 'auto',
                transition: 'margin-left 0.2s',
                display: 'flex',
            }}>
                <RetrofitSolutionDrawerHandle
                    currNode={currNode}
                    layoutRef={layoutRef}
                    useSider={useSider}
                    openDrawer={openDrawer}
                    setOpenDrawer={setOpenDrawer}
                ></RetrofitSolutionDrawerHandle>
                <div className="retrofit-wrapper" style={{ flex: 1}}>
                    <h1 className="title" style={{ marginTop: "0.5em" }}>
                        {t(tl.retroFitSelector.title)}
                    </h1>
                    <p className="subtitle"></p>

                    {/* Top bar: dropdown + calculate button */}
                    <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "1rem", flexWrap: "wrap", marginBottom: "1rem" }}>
                        <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
                            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                            <span style={{ fontSize: "1.2rem" }}>
                                {t(tl.retroFitSelector.sel_build)}
                            </span>
                                <Select
                                    value={selectedHouseOption}
                                    options={currHouseOptions}
                                    onChange={(_, newOption) => setSelectedHouseOption(newOption as SelectOption)}
                                    placeholder={t(tl.retroFitSelector.sel_address)}
                                    showSearch={{
                                        optionFilterProp: 'label',
                                        filterOption: (input, option) =>
                                            String(option?.label ?? "").toLowerCase().includes(input.toLowerCase())
                                    }}
                                    labelRender={({ label, value }) =>
                                        parseInt(String(value)) === -1 ? (
                                            <span style={{ color: "blueviolet", fontWeight: "bold", fontSize: "1.2rem" }}>
                                            {t(tl.retroFitSelector.custom_select)}
                                        </span>
                                        ) : (
                                            <span style={{ fontSize: "1.2rem" }}>{label}</span>
                                        )
                                    }
                                    optionRender={({ label, value }) =>
                                        parseInt(String(value)) === -1 ? (
                                            <span style={{ color: "blueviolet", fontSize: "1.2rem" }}>
                                            {t(tl.retroFitSelector.custom_select)}
                                        </span>
                                        ) : (
                                            <span style={{ fontSize: "1.2rem" }}>{label}</span>
                                        )
                                    }
                                    popupMatchSelectWidth={false}
                                    styles={{input: {
                                            fontSize: "1.2rem",
                                            textShadow: "0 0 10px white, 0 0 10px white, 0 0 10px white, 0 0 10px white, 0 0 10px white, 0 0 4px white"
                                        }}}
                                    style={{ minWidth: "200px" }}
                                />
                            </div>
                            {selectedHouseOption?.value === "-1" && houseLookup && (() => {
                                const baseId = String(houseLookup.get("-1")?.id);
                                const baseName = currHouseOptions.find(o => o.value === baseId)?.label;
                                return baseName ? (
                                    <Typography.Text type="secondary" style={{ fontSize: "0.85rem", paddingLeft: "4px" }}>
                                        {t(tl.retroFitSelector.custom_based_on)}{baseName}
                                    </Typography.Text>
                                ) : null;
                            })()}
                        </div>
                        <Button
                            type="primary"
                            onClick={handleCalculate}
                            style={{ fontSize: "1.4rem"}}
                            disabled={loadingSolution}
                            loading={loadingSolution}
                        >
                            {t(tl.retroFitSelector.btn_calc)}
                        </Button>
                    </div>
                    {!useSider && (
                        <Button
                            type="text"
                            icon={openDrawer ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
                            onClick={() => setOpenDrawer(!openDrawer)}
                            size="small"
                        >
                        <span style={{ fontWeight: 600, fontSize: 14 }}>
                            {openDrawer
                                ? (t(tl.retroFitSelector.btn_hide_build))
                                : (t(tl.retroFitSelector.btn_show_build))
                            }
                        </span>
                        </Button>
                    )}
                    <div>
                        {/* Main content: selector left, solution center */}
                        {houseLookup && selectedHouseOption ? (
                            <RetrofitSolutionViewer
                                currSolution={currSolution}
                                settingCustomValues={settingCustomValues}
                                loadingSolution={loadingSolution}
                            />
                        ) : (
                            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} />
                        )}
                    </div>
                </div>
            </Content>
        </Layout>
    )
};


export default RetrofitWrapper;