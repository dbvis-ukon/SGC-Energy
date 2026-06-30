import React, {useEffect} from "react";

import {TabNode} from "flexlayout-react";
import {useLayout} from "../../component-ui/flex-layout/flex-layout-context/LayoutManagerContext.tsx";
import {useTranslationContext} from "../../translation-handler-context/translation-context.tsx";

import "./Imprint.css";
import {Skeleton} from "antd";

interface ImprintWidgetProps {
    currNode: TabNode;
}

const ImprintPage: React.FC<ImprintWidgetProps> = ({
    currNode
}) => {

    const { changeName } = useLayout();
    const { t, tl } = useTranslationContext()

    useEffect(() => {
        changeName(currNode.getId(), t(tl.imprint.short_title));
    }, [t]);


    return (
        <div className="imprint-page-wrapper">
            <div className="imprint-wrapper">
                <div className="imprint-content">
                    <h1>{t(tl.imprint.title)}</h1>

                    <section>
                        <Skeleton>
                            <p>
                                Die Webseite wird im Zuge des Smart Green City Projekts "
                                <a target="_blank" rel="noopener noreferrer">
                                    Link
                                </a>" unter der
                                Leitung der Arbeitsgruppen Bla an der&nbsp;
                                <a target="_blank" rel="noopener noreferrer">
                                    Link
                                </a> in Zusammenarbeit mit der&nbsp;
                                <a target="_blank" rel="noopener noreferrer">
                                    Link
                                </a> und der&nbsp;
                                <a target="_blank" rel="noopener noreferrer">
                                    Link
                                </a> entwickelt.
                            </p>
                            <br/>
                            <p>
                                Das Projekt wird im Rahmen des Programms Smart Green City&nbsp;
                                <a  target="_blank" rel="noopener noreferrer">
                                    Link
                                </a> zusammen mit der Bla
                                durchgeführt. Finanziert wird es über das Förderprogramm Modellprojekte Smart Cities des
                                Bundesministeriums für Wohnen, Stadtentwicklung und Bauwesen (BMWSB)&nbsp;
                                <a  target="_blank" rel="noopener noreferrer">
                                    Link
                                </a>
                            </p>
                        </Skeleton>
                    </section>

                    <section>
                        <h2>Anschrift des Diensteanbieters (Angaben gemäß § 5 TMG)</h2>
                        <Skeleton>
                            <p>
                                Anschrift der Verantwortlichen Personen

                            </p>
                        </Skeleton>
                    </section>

                    <section>
                        <h2>Inhaltliche Verantwortung für die Website (Angabe nach § 18 Abs. 2 MStV)</h2>
                        <Skeleton>
                            <p>
                                Anschrift der Verantwortlichen Personen

                            </p>
                            <p className="mt-2">
                                Tel.: +01 2345 67-8910
                            </p>
                        </Skeleton>
                    </section>
                    <section>
                        <h2>Kontakt</h2>
                        <Skeleton>
                            <p>
                                Bitte nutzen Sie die folgenden E-Mail-Adresse für Anmerkungen zur Website:<br/>

                                    <a >
                                       Email Addresse
                                    </a>
                            </p>
                        </Skeleton>
                    </section>

                    <section>
                        <h2>Haftung für Inhalte und externe Links</h2>
                        <p>
                            Die Inhalte dieser Seite werden mit größter Sorgfalt erstellt. Für die Richtigkeit,
                            Vollständigkeit und Aktualität der Inhalte können wir jedoch keine Gewähr übernehmen.
                            Als Diensteanbieter sind wir für die eigenen Inhalte, die die Webseite zur Nutzung bereit hält,
                            nach den allgemeinen Gesetzen verantwortlich. Von diesen eigenen Inhalten sind Querverweise
                            (externe Links) auf die von anderen Anbietern bereit gehaltenen Inhalte zu unterscheiden.
                            Diese fremden Inhalte stammen nicht von uns und spiegeln auch nicht unsere Meinung wider,
                            sondern dienen lediglich der Information. Wir machen uns diese Inhalte nicht zu eigen.
                            Sollten Inhalte von unserer Webseite oder von verlinkten Seiten gegen geltende
                            Rechtsvorschriften verstoßen, dann bitten wir um umgehende Benachrichtigung. Wir werden den
                            Inhalt dann schnellstmöglich prüfen und geeignete Maßnahmen einleiten.
                        </p>
                    </section>

                    <section>
                        <h2>Urheberrecht</h2>
                        <p>
                            Die auf dieser Website veröffentlichten Inhalte (Texte, Bilder, Grafiken, Layout usw.)
                            unterliegen in der Regel dem Schutz des Urheberrechts und dürfen damit beispielsweise weder
                            kopiert, verändert noch auf anderen Webseiten verwendet werden. Jede vom Urheberrechtsgesetz
                            nicht zugelassene Verwertung bedarf der vorherigen ausdrücklichen Zustimmung des jeweiligen
                            Autors bzw. Erstellers. Für Anfragen wenden Sie sich bitte an die oben genannte E-Mail-Adresse.
                        </p>
                    </section>
                </div>
            </div>
        </div>
    );
};

export default ImprintPage;