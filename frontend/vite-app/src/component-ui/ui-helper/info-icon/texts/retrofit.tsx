import {LocalizedExplainer} from "../explainer-types.ts";
import {SeeAlso} from "../explainer-helpers.tsx";


export const retrofitExplainers = {
    heating_load_method: {
        "de-DE": {
            title: "Heizlast",
            body: (
                <>
                    <p>
                        Die Heizlast ist die Wärmeleistung in kW, die ein Gebäude an den kältesten Tagen des
                        Jahres maximal benötigt, um die gewünschte Raumtemperatur zu halten. Sie bestimmt, wie
                        groß die Heizung ausgelegt werden muss.
                    </p>
                    <p>
                        Die Heizlast wird gegenwärtig nach DIN/TS 18599 berechnet. Eine Umstellung auf
                        DIN EN 12831 ist geplant.
                    </p>
                </>
            ),
        },
        "en-US": {
            title: "Heating load",
            body: (
                <>
                    <p>
                        The heating load is the maximum heat output in kW a building needs on the coldest days
                        of the year to maintain the desired indoor temperature. It determines how large the
                        heating system has to be.
                    </p>
                    <p>
                        The heating load is currently calculated according to DIN/TS 18599. A switch to
                        DIN EN 12831 is planned.
                    </p>
                </>
            ),
        },
    },
    heating_feasibility: {
        "de-DE": {
            title: "Realisierbarkeit",
            body: (
                <>
                    <p>
                        Die Kostenschätzung setzt voraus, dass die jeweilige Wärmeversorgung am Gebäude
                        umgesetzt werden kann.
                    </p>
                    <p>
                        <strong>Fernwärme</strong> ist nur möglich, wenn ein Wärmenetz in der Nähe verfügbar ist
                        und ein Anschluss angeboten wird. Für eine <strong>Wärmepumpe</strong> braucht es einen
                        geeigneten Aufstellort, dabei sind Geräuschentwicklung, Schallschutz und vorgeschriebene
                        Abstände zu beachten.
                    </p>
                    <p>
                        Wird das Gebäude bisher dezentral beheizt (z. B. mit Etagenheizungen oder Einzelöfen),
                        muss gegebenenfalls auf eine <strong>zentrale Wärmeversorgung</strong> umgestellt werden
                        (siehe <SeeAlso id="heating_pipes">Heizleitungen</SeeAlso>).
                    </p>
                </>
            ),
        },
        "en-US": {
            title: "Feasibility",
            body: (
                <>
                    <p>
                        The cost estimate assumes that the respective heat supply can be implemented at the
                        building.
                    </p>
                    <p>
                        <strong>District heating</strong> is only possible if a heating network is available
                        nearby and a connection is offered. A <strong>heat pump</strong> requires a suitable
                        installation site, taking into account noise emissions, sound insulation and required
                        distances.
                    </p>
                    <p>
                        If the building is currently heated decentrally (e.g. with floor-by-floor heating or
                        individual stoves), it may have to be converted to a <strong>central heat
                        supply</strong> (see <SeeAlso id="heating_pipes">heating pipes</SeeAlso>).
                    </p>
                </>
            ),
        },
    },
    heating_pipes: {
        "de-DE": {
            title: "Heizleitungen",
            body: (
                <>
                    <p>
                        Beim Austausch der Heizung können auch Kosten in der Heizungsperipherie anfallen, z.B.
                        für die Erneuerung von Verteilleitungen, Heizkörpern oder den Einbau einer
                        Fußbodenheizung.
                    </p>
                    <p>
                        Wurde das Gebäude bisher dezentral beheizt, muss unter Umständen erstmals eine zentrale
                        Wärmeverteilung eingebaut oder ein bestehendes Verteilsystem erweitert werden. Auch diese
                        Kosten sind hier enthalten, ebenso Nebenarbeiten wie Brandabschottungen oder das
                        Verkleiden von Rohrleitungen.
                    </p>
                </>
            ),
        },
        "en-US": {
            title: "Heating pipes",
            body: (
                <>
                    <p>
                        Replacing the heating system can also involve costs for the heating periphery, e.g.
                        renewing distribution pipes and radiators or installing underfloor heating.
                    </p>
                    <p>
                        If the building was previously heated decentrally, a central heat distribution system
                        may have to be installed for the first time, or an existing one extended. These costs
                        are included here as well, along with ancillary work such as fire stopping or boxing
                        in pipes.
                    </p>
                </>
            ),
        },
    },
    annual_costs: {
        "de-DE": {
            title: "Jährliche Gesamtkosten",
            body: (
                <p>
                    Die jährlichen Gesamtkosten setzen sich aus den einmaligen Investitionskosten und den laufenden Kosten für Wartung und Energie zusammen. Damit sich einmalige und laufende
                    Kosten vergleichen lassen, werden sie nach der Annuitätenmethode gemäß VDI 2067 berechnet.
                    Die Investitionskosten werden dabei mit einem Zinssatz über die durchschnittliche Lebensdauer
                    der jeweiligen Anlage oder Maßnahme auf gleich hohe jährliche Beträge verteilt.
                </p>
            ),
        },
        "en-US": {
            title: "Total annual costs",
            body: (
                <p>
                    The total annual costs consist of the one-off investment costs and the running
                    costs for maintenance and energy. To make one-off and running costs comparable, they are
                    calculated using the annuity method according to VDI 2067. The investment costs are spread
                    over the average lifetime of the respective system or measure as equal annual amounts, taking an interest rate
                    into account.
                </p>
            ),
        },
    },
    energy_costs: {
        "de-DE": {
            title: "Energiekosten",
            body: (
                <>
                    <p>
                        Die Energiekosten ergeben sich aus dem Energiebedarf und den Energiepreisen.
                    </p>
                    <p>
                        Die <strong>Energiepreise</strong> sind Nettopreise (exkl. MwSt.). Sie orientieren sich an
                        durchschnittlichen Preisen für private Haushalte in Deutschland nach Daten des
                        Statistischen Bundesamts (Destatis) und des Verbraucherzentrale Bundesverbands. Die
                        tatsächlichen Preise können je nach Anbieter, Tarif und Region abweichen. Die Werte
                        lassen sich deshalb individuell anpassen.
                    </p>
                </>
            ),
        },
        "en-US": {
            title: "Energy costs",
            body: (
                <>
                    <p>
                        The energy costs result from the energy demand and the energy prices.
                    </p>
                    <p>
                        The <strong>energy prices</strong> are net prices (excl. VAT). They are based on average prices for
                        private households in Germany, using data from the Federal Statistical Office (Destatis)
                        and the Federation of German Consumer Organisations (vzbv). Actual prices may differ
                        depending on supplier, tariff and region. The values can therefore be adjusted
                        individually.
                    </p>
                </>
            ),
        },
    },
    amortization: {
        "de-DE": {
            title: "Amortisation",
            body: (
                <>
                    <p>
                        Die Amortisation gibt an, nach wie vielen Jahren sich Sanierungsmaßnahmen durch die
                        eingesparten Energiekosten bezahlt gemacht haben. Sie ergibt sich aus den Kosten der
                        Maßnahmen geteilt durch die jährliche Energiekosteneinsparung.
                    </p>
                    <p>
                        Zinsen, Preissteigerungen, Wartungskosten und Fördermittel fließen nicht in die Berechnung
                        ein. Auch Fixkosten wie Gerüst, Bauplanung und Energieberatung sowie die Kosten für die
                        Wärmepumpe oder den Fernwärmeanschluss sind nicht enthalten. Die Heiztechnologie
                        beeinflusst aber, wie hoch die eingesparten Energiekosten ausfallen.
                    </p>
                </>
            ),
        },
        "en-US": {
            title: "Amortisation",
            body: (
                <>
                    <p>
                        The amortisation indicates after how many years retrofit measures have paid for
                        themselves through the saved energy costs. It is calculated as the costs of the
                        measures divided by the annual energy cost savings.
                    </p>
                    <p>
                        Interest, price increases, maintenance costs and subsidies are not included in the
                        calculation. Fixed costs such as scaffolding, construction planning and energy consulting,
                        as well as the costs of the heat pump or the district heating connection, are not
                        included either. The heating technology does, however, affect how high the energy cost
                        savings are.
                    </p>
                </>
            ),
        },
    },
    measure_order: {
        "de-DE": {
            title: "Reihenfolge der Maßnahmen",
            body: (
                <p>
                    Die Einzelmaßnahmen sind nach ihrer Einsparung pro Euro sortiert. Je weiter vorne eine
                    Maßnahme steht, desto höher ist ihre jährliche Wärmeeinsparung pro investiertem Euro. Für jede
                    Position wird schrittweise die Maßnahme ermittelt, die zusätzlich zu den davor genannten die
                    größte Einsparung pro Euro bringt. Fixkosten wie Gerüst, Bauplanung und Energieberatung
                    werden nicht berücksichtigt.
                </p>
            ),
        },
        "en-US": {
            title: "Order of measures",
            body: (
                <p>
                    The individual measures are sorted by their savings per euro. The further up a measure is
                    listed, the higher its annual heat savings per euro invested. For each position, the
                    measure that brings the greatest savings per euro in addition to those listed before it is
                    determined step by step. Fixed costs such as scaffolding, construction planning and energy
                    consulting are not taken into account.
                </p>
            ),
        },
    },
    transmission_heat_loss: {
        "de-DE": {
            title: "Wärmetransferkoeffizient für Transmission",
            body: (
                <p>
                    Der Wärmetransferkoeffizient für Transmission (in W/K) gibt an, wie groß der Wärmestrom ist,
                    der über ein Bauteil verloren geht, bezogen auf die Temperaturdifferenz zwischen innen und
                    außen. Er ergibt sich aus der Fläche des Bauteils und seinem U-Wert. Je kleiner der Wert,
                    desto weniger Wärme geht über das Bauteil verloren.
                </p>
            ),
        },
        "en-US": {
            title: "Transmission heat transfer coefficient",
            body: (
                <p>
                    The transmission heat transfer coefficient (in W/K) indicates the heat flow lost through a
                    building element, relative to the temperature difference between inside and outside. It is
                    calculated from the element's area and its U-value. The lower the value, the less heat is
                    lost through the element.
                </p>
            ),
        },
    },
} satisfies Record<string, LocalizedExplainer>;
