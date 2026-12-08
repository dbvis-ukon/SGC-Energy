import {LocalizedExplainer} from "../explainer-types.ts";
import {SeeAlso} from "../explainer-helpers.tsx";


export const generalExplainers = {
    heat_demand: {
        "de-DE": {
            title: "Wärmebedarf",
            body: (
                <>
                    <p>
                        Der Wärmebedarf ist die Energiemenge in kWh, die pro Jahr für Raumwärme und Warmwasser
                        bereitgestellt werden muss.
                    </p>
                    <p>
                        Berechnet wird er für jedes Gebäude nach DIN/TS 18599 (Monatsbilanzverfahren) und dann für
                        <SeeAlso id="building_cluster">Gebäudecluster</SeeAlso> und das ganze Quartier aufsummiert. Dabei wird die Energie berücksichtigt, die
                        der Wärmeerzeuger an das Gebäude abgibt (Erzeugernutzwärmeabgabe). Verluste bei Speicherung
                        und Verteilung im Gebäude sind darin enthalten, Verluste bei der Erzeugung jedoch nicht. Der
                        Wärmebedarf hängt deshalb nicht davon ab, mit welcher Technologie geheizt wird.
                    </p>
                    <p>
                        Teilt man den Wärmebedarf eines Gebäudes durch seine beheizte Fläche, erhält man
                        den <strong>spezifischen Wärmebedarf</strong> in kWh/m² pro Jahr.
                    </p>
                </>
            ),
        },
        "en-US": {
            title: "Heat demand",
            body: (
                <>
                    <p>
                        Heat demand is the amount of energy in kWh that has to be provided per year for space
                        heating and hot water.
                    </p>
                    <p>
                        It is calculated for each building according to DIN/TS 18599 (monthly balance method) and
                        then summed up for <SeeAlso id="building_cluster">building clusters</SeeAlso> and the whole neighbourhood. It covers the energy the
                        heat generator delivers to the building (generator heat output). Losses from storage and
                        distribution within the building are included, losses during generation are not. Heat
                        demand therefore does not depend on which technology is used for heating.
                    </p>
                    <p>
                        Dividing a building's heat demand by its heated floor area gives the <strong>specific heat
                        demand</strong> in kWh/m² per year.
                    </p>
                </>
            ),
        },
    },
} satisfies Record<string, LocalizedExplainer>;
