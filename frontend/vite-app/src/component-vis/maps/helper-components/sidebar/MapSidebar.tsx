import React, {useEffect, useMemo} from "react";
import {Collapse, Divider, Select, Typography} from 'antd';
import {ClusterToSolutionResponse, OutputGridNetworkResponse} from "../../../../api-handler/optimization-data-types.ts";
import RecursiveRenderer from "./RecursiveRenderer.tsx";

import "./sidebar-styles.css"

type InfoLine = {
    label: string;
    value: string;
};

function formatMillionValue(valueInMillions: number): string {
    const fullValue = Math.round(Math.abs(valueInMillions) * 1_000_000);

    return fullValue
        .toLocaleString('de-DE'); // German number format: "1.234.567"
}


interface MapSideBarProps {
    selectedScenario: InfoLine,
    setSelectedScenario: (scenario: InfoLine) => void,
    scenarios: { [id: number]: OutputGridNetworkResponse },
    selectedCluster: number,
    clusterToSolutionMap: ClusterToSolutionResponse,
}

const MapSideBar: React.FC<MapSideBarProps> = ({
                                                   selectedScenario,
                                                   setSelectedScenario,
                                                   scenarios,
                                                   selectedCluster,
                                                   clusterToSolutionMap
                                               }) => {

    const scenarioOptions: InfoLine[] = useMemo(() => {
        if (!scenarios) return [{label: "None", value: "-1"}]
        const options: InfoLine[] = []
        Object.values(scenarios).forEach((scenarioData) => {
            options.push({label: scenarioData.name ?? String(scenarioData.id), value: String(scenarioData.id)})
        });
        return options
    }, []);

    const currScenario: OutputGridNetworkResponse = useMemo(() => {
        //console.log(scenarios, Object.keys(scenarios), selectedScenario, selectedScenario.value)
        return scenarios[parseInt(selectedScenario.value)]
    }, [scenarios, selectedScenario]);

    useEffect(() => {
        //console.log(scenarioOptions)
        setSelectedScenario(scenarioOptions[0])
    }, [scenarioOptions]);


    const setCurrScenario = (value?: InfoLine | InfoLine[]) => {
        if (value == undefined) {
            return
        } else if (Array.isArray(value)) {
            return
        }
        setSelectedScenario(value)
    }


    return (
        <div
            style={{
                position: 'absolute',
                top: 0,
                right: 0,
                height: '100%',
                width: '25vw', // A fourth of the screen
                background: 'rgba(0,0,0,0.75)',
                backdropFilter: 'blur(10px)',
                WebkitBackdropFilter: 'blur(10px)',
                color: '#fff',
                padding: '0 16px 16px 16px',
                overflowY: 'auto',
                boxShadow: '0 0 10px rgba(0,0,0,0.3)',
                zIndex: 999,
            }}
        >
            <div style={{marginBottom: 24}}>
                <Typography.Title level={3} style={{color: 'white', marginBottom: 16}}>
                    Szenario Auswahl
                </Typography.Title>
                <Select
                    value={selectedScenario}
                    onChange={(_, option) => {
                        setCurrScenario(option);
                    }}
                    options={scenarioOptions}
                    style={{width: '100%'}}
                    styles={{
                        popup: {
                            root: {
                                zIndex: 1001,
                            }
                        },
                    }}
                >
                    {/*scenarioOptions.map((option) => (
                        <Select.Option key={option.value} value={option.value}>
                            {option.label}
                        </Select.Option>
                    ))*/}
                </Select>
            </div>

            <Divider style={{borderColor: 'rgba(255,255,255,0.2)'}}/>

            {currScenario &&
                <>
                    <Typography.Title level={4} style={{color: 'white', marginBottom: 8}}>
                        Szenario Kosten
                    </Typography.Title>

                    {Object.entries(currScenario.costs)
                        .map(([key, value], i) => (
                            <div
                                key={i}
                                style={{
                                    display: 'grid',
                                    gridTemplateColumns: '1fr auto',
                                    gap: '12px',
                                    alignItems: 'start',
                                    marginBottom: '12px',
                                }}
                            >
                            <span
                                style={{
                                    textAlign: 'left',
                                    overflowWrap: 'break-word',
                                    fontWeight: 500,
                                }}
                            >
                                {costNameMap[key]}
                            </span>
                                <span
                                    style={{
                                        textAlign: 'right',
                                        whiteSpace: 'nowrap',
                                        overflow: 'hidden',
                                        textOverflow: 'ellipsis',
                                        maxWidth: '160px',
                                    }}
                                    title={formatMillionValue(value) + "€"}
                                >
                                {formatMillionValue(value) + "€"}
                            </span>
                            </div>
                        ))}

                </>
            }

            <Divider style={{borderColor: 'rgba(255,255,255,0.2)'}}/>

            <Typography.Title level={4} style={{color: 'white', marginBottom: 5}}>
                Häusergruppen Informationen
            </Typography.Title>
            {!currScenario || selectedCluster === -1 ? (
                <>
                    {"   Bitte wähle eine Häusergruppe auf der Karte"}
                </>
            ) : (
                <>
                    <div style={{marginLeft: 10}}>
                        <Typography.Title level={5} style={{color: "white"}}>
                            (Verbraucher) Knoten:
                        </Typography.Title>

                        <Collapse
                            accordion
                            ghost
                            style={{marginLeft: 10, color: "white"}}
                            className="my-white-collapse"
                            items={Object.entries(
                                currScenario.vertices
                            )
                                .filter(([_, value]) =>
                                    clusterToSolutionMap[selectedCluster]["nodes"].includes(value.id)
                                )
                                .reverse()
                                .map(([_, value]) => ({
                                    key: String(value.id),
                                    label: `Knoten #${value.id}`,
                                    children: (
                                        <RecursiveRenderer
                                            data={value}
                                            nameMap={nodeNameMap}
                                            unitMap={unitMap}
                                        />
                                    ),
                                }))}
                        />
                    </div>
                    <div style={{marginLeft: 10}}>
                        <Typography.Title level={5} style={{color: "white"}}>
                            Verbindungsleitungen:
                        </Typography.Title>

                        <Collapse
                            accordion
                            ghost
                            style={{marginLeft: 10, color: "white"}}
                            className="my-white-collapse"
                            items={Object.entries(
                                currScenario.edges
                            )
                                .filter(([_, value]) =>
                                    clusterToSolutionMap[selectedCluster]["edges"].includes(value.id)
                                )
                                .map(([_, value]) => ({
                                    key: String(value.id),
                                    label: `Verbindung #${value.id}`,
                                    children: (
                                        <RecursiveRenderer
                                            data={value}
                                            nameMap={edgeNameMap}
                                            unitMap={unitMap}
                                        />
                                    ),
                                }))}
                        />
                    </div>
                </>
            )}

        </div>
    );
};
export default MapSideBar;


export const costNameMap: Record<string, string> = {
    "elec": "Gesamtkosten für Strom p.a.",
    "heat": "Gesamtkosten für Wärme p.a.",
    "inj": "Gesamtkosten Ausbau Einspeisepunkte",
    "cable": "Gesamtkosten Stromleitungen",
    "tec": "Gesamtkosten Installation Wärmetechnologie",
    "pipe": "Gesamtkosten Fernwärmeleitungen",
    "total": "Gesamtkosten p.a.",
}

export const nodeNameMap: Record<string, string> = {
    "id": "Knoten Nummer",

    "U": "Spannung (V)",
    "p": "Druck Fernwärme (bar)",
    "t": "Wärmeerzeuger Technologie",
    "rload": "Leistungsbedarf nach Sanierung (MW)",
    "cload": "Leistungsbedarf Wärmeerzeuger (MW)",
    "injload": "Einspeiseleistung (MW)",
    "rconspt": "Energiebedarf nach Sanierung (GWh p.a.)",
    "cconspt": "Energiebedarf (GWh p.a.)",
    "injconspt": "Eingespeiste Energie (GWh p.a.)",
    "injload_p": "Leistung für Pumpe (Fernwärme)",
    "injload_T": "Leistung für Wassererhitzung (Fernwärme)",

    // nested values:
    "elec": "Elektrisch",
    "heat": "Wärme / Heizung",
    "dh": "Fernwärme",
    "hp": "Wärmepumpe",
    "h_supply": "Vorlauf",
    "h_return": "Rücklauf",
}
export const edgeNameMap: Record<string, string> = {
    "id": "Verbindungsstück Nummer",

    "epar": "Anzahl paralleler Rohre / Leitungen",
    "P_e": "Leistung Strom (MW)",
    "P_dh": "Leistung Fernwärme (MW)",
    "pbar": "Druckdifferenz Fernwärme (bar)",
    "T": "Temperatur (°C)",
    "v": "Fließgeschwindigkeit Wasser Fernwärme (m/s)",

    // nested values:
    "elec": "Strom",
    "h_supply": "Vorlauf",
    "h_return": "Rücklauf",
    "f_in": "Einspeisung",
    "f_out": "Verbraucher"
}


export const unitMap: Record<string, string> = {
    "P_e": "MW",
    "P_dh": "MW",
    "p": "Bar",
    "P": "Bar",
    "pbar": "Bar",
    "t (dh)": "Fernwärme",
    "t (hp)": "Wärmepumpe",
    "T": "°C",
    "v": "m/s",
    "U": "V",
    "rload": "MW",
    "r_load": "MW",
    "cload": "MW",
    "injload": "MW",
    "rconspt": "GWh p.a.",
    "cconspt": "GWh p.a.",
    "injconspt": "GWh",
    "injload_p": "MW",
    "injload_T": "MW"
}

