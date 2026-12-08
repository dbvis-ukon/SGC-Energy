import React from "react";

import "./Imprint.css";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";

/**
 * Imprint template of the open-source version. Whoever runs this application publicly must fill in their own
 * details here; the texts below are placeholders and not legal advice.
 */
const ImprintPage: React.FC = () => {

    const {t, tl} = useTranslationContext()

    return (
        <div className="imprint-page-wrapper">
            <div className="imprint-wrapper">
                <div className="imprint-content">
                    <h1>{t(tl.imprint.title)}</h1>

                    <section>
                        <h2>Verantwortliche Stelle</h2>
                        <p>
                            <b>[Name der Organisation / des Betreibers]</b><br/>
                            [Straße und Hausnummer]<br/>
                            [Postleitzahl Ort], [Land]<br/>
                            <br/>
                            Tel.: [Telefonnummer]<br/>
                            E-Mail: [E-Mail-Adresse]<br/>
                        </p>

                        <h3>Inhaltliche Verantwortung</h3>
                        <p>
                            [Name der verantwortlichen Person]<br/>
                            [Anschrift]<br/>
                            E-Mail: [E-Mail-Adresse]
                        </p>

                        <h3>Externe Links</h3>
                        <p>
                            Als Diensteanbieter sind wir für die eigenen Inhalte, die diese Website zur Nutzung
                            bereithält, nach den allgemeinen Gesetzen verantwortlich. Von diesen eigenen Inhalten sind
                            Querverweise (externe Links) auf die von anderen Anbietern bereitgehaltenen Inhalte zu
                            unterscheiden. Diese fremden Inhalte stammen nicht von uns und spiegeln auch nicht unsere
                            Meinung wider, sondern dienen lediglich der Information. Sollten Inhalte dieser Website oder
                            von verlinkten Seiten gegen geltende Rechtsvorschriften verstoßen, bitten wir um umgehende
                            Benachrichtigung.
                        </p>
                    </section>

                    <section>
                        <h2>Urheberrechtshinweis</h2>

                        <p>
                            Der Quellcode dieser Anwendung steht unter der MIT-Lizenz. Die zugehörigen Lizenztexte
                            befinden sich im Quellcode-Repository.
                        </p>

                        <h3>Verwendete Drittanbieter-Software und Kartendaten</h3>

                        <p>
                            Für die Erstellung dieser Website wurden Open-Source-Bibliotheken und weitere Software von
                            Drittanbietern verwendet. Diese unterliegen den Urheberrechten ihrer jeweiligen Autorinnen
                            und Autoren und werden gemäß ihren Lizenzbedingungen genutzt.
                        </p>

                        <p>
                            Die auf dieser Website dargestellten Karten basieren auf Kartendaten von&nbsp;
                            {t(tl.homepage.osm_attribution)}, die unter der Open Database License (ODbL) verfügbar sind,
                            sowie auf Kartenkacheln von © CARTO. Die erforderlichen Urheberrechtshinweise werden direkt
                            in der Kartendarstellung angezeigt.
                        </p>
                    </section>

                </div>
            </div>
        </div>
    );
};

export default ImprintPage;
