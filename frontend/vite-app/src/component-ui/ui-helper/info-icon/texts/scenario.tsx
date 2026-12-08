import {LocalizedExplainer} from "../explainer-types.ts";
import {SeeAlso, SourcesLink} from "../explainer-helpers.tsx";
import {SettingOutlined} from "@ant-design/icons";


export const scenarioExplainers = {
    scenario_map: {
        "de-DE": {
            title: "Szenarienkarte",
            body: (
                <>
                    <p>
                        Die Karte zeigt, wie sich unterschiedliche Konzepte zur Energieversorgung auf das
                        Quartier auswirken. Wählen Sie oben ein Szenario aus, um die Ergebnisse zu vergleichen.
                    </p>
                    <p>Alle Werte sind modellbasierte Abschätzungen auf Grundlage offener Daten.</p>
                </>
            ),
        },
        "en-US": {
            title: "Scenario map",
            body: (
                <>
                    <p>
                        The map shows how different energy supply concepts affect the neighbourhood.
                        Select a scenario above to compare the results.
                    </p>
                    <p>All values are model-based estimates derived from open data.</p>
                </>
            ),
        },
    },
    scenario_building_approximation: {
        "de-DE": {
            title: "Sanierungsberechnung",
            body: (
                <p>
                    Die hier angezeigten Werte kommen aus der Optimierung des gesamten Quartiers. Für eine schnellere
                    Berechnung werden Näherungen für Energiebedarf und Kosten verwendet. Der Sanierungsrechner
                    rechnet für einzelne Gebäude genauer, weshalb die Werte dort leicht abweichen können.
                </p>
            ),
        },
        "en-US": {
            title: "Retrofit calculation",
            body: (
                <p>
                    The values shown here come from the optimization of the whole district. To speed up the
                    calculation, approximations are used for energy demand and costs. The retrofit calculator is
                    more precise for individual buildings, so its values may differ slightly.
                </p>
            ),
        },
    },
    scenario_selection: {
        "de-DE": {
            title: "Szenarioauswahl",
            body: (
                <>
                    <p>
                        Jedes Szenario liefert einen Vorschlag, wie das Quartier künftig mit Wärme und Strom versorgt
                        werden kann. Berechnet wird es mithilfe mathematischer Optimierung. Sie wählt für jedes
                        Gebäude <SeeAlso id="heating_technology">Heiztechnologie</SeeAlso> und Sanierungsmaßnahmen aus und plant die dafür nötigen Netze. Alle
                        Ergebnisse beruhen auf Annahmen, etwa zu <SeeAlso id="energy_costs">Energiepreisen</SeeAlso>, Investitionskosten und Zinssätzen.
                        Diese finden Sie in den Einstellungen (<SettingOutlined/>) und in
                        den <SourcesLink>Quellen</SourcesLink>.
                    </p>
                    <p>
                        Im <strong>optimalen Szenario</strong> entscheidet die Optimierung ohne weitere Vorgaben.
                        Optimal bedeutet, dass die <SeeAlso id="annual_costs">jährlichen Gesamtkosten</SeeAlso> des
                        ganzen Quartiers so niedrig wie möglich sind, über alle Gebäude, Netze und Energieträger
                        hinweg. Es ist also das günstigste Energiekonzept für das Quartier als Ganzes. Für jedes
                        einzelne Gebäude muss es nicht das günstigste sein.
                    </p>
                    <p>
                        In den <strong>übrigen Szenarien</strong> bekommt die Optimierung zusätzliche Vorgaben, meist
                        zum <SeeAlso id="technology_mix">Technologiemix</SeeAlso>, zum <SeeAlso id="retrofit_progress">Sanierungsgrad</SeeAlso> oder zu den <SeeAlso id="injection_point">Einspeisepunkten</SeeAlso>, und sucht innerhalb dieser
                        Vorgaben wieder die günstigste Lösung. Der Vergleich der Szenarien zeigt, was eine Vorgabe
                        verändert und was sie kostet.
                    </p>
                </>
            ),
        },
        "en-US": {
            title: "Scenario selection",
            body: (
                <>
                    <p>
                        Each scenario offers a proposal for how the neighbourhood could be supplied with heat and
                        electricity in the future. It is calculated using mathematical optimisation, which selects
                        the <SeeAlso id="heating_technology">heating technology</SeeAlso> and retrofit measures for each building and plans the networks they
                        require. All results are based on assumptions, for example about <SeeAlso id="energy_costs">energy prices</SeeAlso>, investment
                        costs and interest rates. You can find them in the settings (<SettingOutlined/>) and in
                        the <SourcesLink>sources</SourcesLink>.
                    </p>
                    <p>
                        In the <strong>optimal scenario</strong>, the optimisation decides without further
                        constraints. Optimal means that the <SeeAlso id="annual_costs">total annual
                        costs</SeeAlso> of the whole neighbourhood are as low as possible, across all buildings,
                        networks and energy carriers. It is therefore the cheapest energy concept for the
                        neighbourhood as a whole. It need not be the cheapest for every single building.
                    </p>
                    <p>
                        In the <strong>other scenarios</strong>, the optimisation is given additional constraints,
                        usually on the <SeeAlso id="technology_mix">technology mix</SeeAlso>, the <SeeAlso id="retrofit_progress">retrofit progress</SeeAlso> or the <SeeAlso id="injection_point">injection points</SeeAlso>, and again looks for
                        the cheapest solution within them. Comparing the scenarios shows what a constraint changes
                        and what it costs.
                    </p>
                </>
            ),
        },
    },
    technology_mix: {
        "de-DE": {
            title: "Technologiemix",
            body: (
                <>
                    <p>
                        Der Technologiemix gibt an, mit welcher <SeeAlso id="heating_technology">Heiztechnologie</SeeAlso> die Gebäude im Quartier beheizt
                        werden. Angegeben wird er als Anteil am <SeeAlso id="heat_demand">Wärmebedarf</SeeAlso>,
                        den die jeweilige Technologie abdeckt.
                    </p>
                </>
            ),
        },
        "en-US": {
            title: "Technology mix",
            body: (
                <>
                    <p>
                        The technology mix indicates which <SeeAlso id="heating_technology">heating technology</SeeAlso> is used to heat the buildings in the
                        neighbourhood. It is given as the share of the <SeeAlso id="heat_demand">heat
                        demand</SeeAlso> covered by each technology.
                    </p>
                </>
            ),
        },
    },
    retrofit_progress: {
        "de-DE": {
            title: "Sanierungsgrad",
            body: (
                <>
                    <p>
                        Der Sanierungsgrad gibt an, welcher Anteil der möglichen Sanierungsmaßnahmen in einem
                        Szenario umgesetzt werden soll, gewichtet nach ihren Kosten. Bei 0 % wird nichts saniert,
                        bei 100 % werden alle Maßnahmen umgesetzt.
                    </p>
                    <p>
                        Ausgewählt werden die Maßnahmen in der <SeeAlso id="measure_order">Reihenfolge ihrer
                        Einsparung pro Euro</SeeAlso>, über alle Gebäude eines Clusters hinweg.
                    </p>
                </>
            ),
        },
        "en-US": {
            title: "Retrofit progress",
            body: (
                <>
                    <p>
                        Retrofit progress indicates what share of the possible retrofit measures is to be
                        implemented in a scenario, weighted by their costs. At 0 % nothing is retrofitted, at
                        100 % all measures are implemented.
                    </p>
                    <p>
                        The measures are selected in the <SeeAlso id="measure_order">order of their savings per
                        euro</SeeAlso>, across all buildings of a cluster.
                    </p>
                </>
            ),
        },
    },
    heating_technology: {
        "de-DE": {
            title: "Heiztechnologie",
            body: (
                <p>
                    Mit einer Heiztechnologie lässt sich ein Gebäude mit Wärme versorgen. In den Szenarien werden
                    zwei Heiztechnologien berücksichtigt. Dezentrale <strong>Wärmepumpen</strong> erzeugen Wärme aus
                    Strom direkt in den einzelnen Gebäuden. Alternativ kann die Wärme zentral erzeugt und über
                    Rohrleitungen verteilt werden. Dafür werden ein <strong>Wärmenetz</strong> und
                    Übergabestationen in den Gebäuden benötigt.
                </p>
            ),
        },
        "en-US": {
            title: "Heating technology",
            body: (
                <p>
                    A heating technology supplies a building with heat. The scenarios consider two heating
                    technologies. Decentralised <strong>heat pumps</strong> generate heat from electricity directly
                    in the individual buildings. Alternatively, the heat can be generated centrally and distributed
                    via pipes. This requires a <strong>heating network</strong> and heat transfer stations in the
                    buildings.
                </p>
            ),
        },
    },
    building_cluster: {
        "de-DE": {
            title: "Gebäudecluster",
            body: (
                <p>
                    Ein Gebäudecluster ist eine Gruppe benachbarter Gebäude. Diese werden für die
                    Szenarienberechnung zusammengefasst, um den Rechenaufwand zu verringern.
                </p>
            ),
        },
        "en-US": {
            title: "Building cluster",
            body: (
                <p>
                    A building cluster is a group of neighbouring buildings. These are combined for the scenario
                    calculation to reduce the computational effort.
                </p>
            ),
        },
    },
    injection_point: {
        "de-DE": {
            title: "Einspeisepunkt",
            body: (
                <>
                    <p>
                        An Einspeisepunkten werden Strom und Wärme in die Netze des Quartiers eingespeist.
                    </p>
                    <p>
                        Die Optimierung legt fest, wie viel Leistung jeder Einspeisepunkt bereitstellen soll und
                        ob die Einspeiseleistung dafür ausgebaut werden muss.
                    </p>
                </>
            ),
        },
        "en-US": {
            title: "Injection point",
            body: (
                <>
                    <p>
                        At injection points, electricity and heat are fed into the networks of the district.
                    </p>
                    <p>
                        The optimisation determines how much power each injection point is to provide and
                        whether the injection capacity needs to be expanded for this.
                    </p>
                </>
            ),
        },
    },
} satisfies Record<string, LocalizedExplainer>;
