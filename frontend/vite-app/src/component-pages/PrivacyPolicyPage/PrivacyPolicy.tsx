import React from "react";

import "./PrivacyPolicy.css";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";

/**
 * Privacy policy template of the open-source version. Whoever runs this application publicly must fill in their own
 * details and check the texts against their hosting setup; this is not legal advice.
 */
const PrivacyPolicyPage: React.FC = () => {
    const {t, tl} = useTranslationContext();

    return (
        <div className="privacy-policy-page-wrapper">
            <div className="privacy-policy-wrapper">
                <div className="privacy-policy-content">
                    <h1>{t(tl.privacy_policy.title)}</h1>

                    <section>
                        <h2>I. Datenschutzbeauftragter</h2>
                        <p>
                            [Kontaktdaten der/des Datenschutzbeauftragten]
                        </p>
                    </section>

                    <section>
                        <h2>II. Name und Anschrift des Verantwortlichen</h2>
                        <p>
                            <b>[Name der Organisation / des Betreibers]</b><br/>
                            [Straße und Hausnummer]<br/>
                            [Postleitzahl Ort], [Land]<br/>
                            E-Mail: [E-Mail-Adresse]
                        </p>
                    </section>

                    <section>
                        <h2>III. Bereitstellung der Website und Erstellung von Logfiles</h2>
                        <p>
                            Diese Website wird auf Servern von [Betreiber / Hosting-Anbieter] betrieben. Beim Aufruf
                            der Website werden durch den Server technisch bedingt Zugriffsdaten kurzzeitig verarbeitet,
                            um die Website auszuliefern und deren Sicherheit zu gewährleisten. Folgende Daten werden
                            dabei in einer Protokolldatei gespeichert:

                            <ul style={{paddingLeft: '1em', listStyleType: 'circle', listStylePosition: 'outside'}}>
                                <li>Datum und Uhrzeit der Anfrage</li>
                                <li>
                                    Adresse und Datenmenge (in Bytes) der angefragten und/oder abgerufenen Ressource
                                </li>
                                <li>IP-Adresse der Besucherin/des Besuchers</li>
                                <li>
                                    Antwort des Servers (HTTP Statuscode, z. B. „Datei übertragen.“ oder „Datei nicht
                                    gefunden“ etc.)
                                </li>
                                <li>
                                    Erkennungsdaten des verwendeten Browser- und Betriebssystems, sofern übermittelt
                                </li>
                                <li>
                                    Website, von der aus der Zugriff erfolgte (zuvor besuchte Website, so genannter
                                    „Referrer“) und verwendeter Suchmaschinen-Suchbegriff, sofern übermittelt
                                </li>
                            </ul>

                            Diese Daten werden nach spätestens [Anzahl] Tagen gelöscht und nicht mit anderen Daten
                            zusammengeführt.
                        </p>
                        <p>
                            Rechtsgrundlage für die Speicherung der Logfiles ist [Rechtsgrundlage].
                        </p>
                    </section>

                    <section>
                        <h2>IV. Verwendung von Cookies</h2>
                        <p>
                            Diese Website verwendet keine Cookies. Da wir weder Tracking noch Analyse noch
                            Benutzerkonten einsetzen, ist kein Wiedererkennen Ihres Browsers erforderlich.
                            Aus diesem Grund wird Ihnen auch kein Cookie-Banner angezeigt.
                        </p>
                    </section>

                    <section>
                        <h2>V. Webanalyse</h2>
                        <p>
                            Wir erheben, speichern und verarbeiten beim Besuch dieser Website keine
                            personenbezogenen Daten. Es gibt keine Benutzerkonten, keine Kontaktformulare,
                            keine Analyse- oder Tracking-Werkzeuge und keine eingebundenen Inhalte von
                            Drittanbietern.
                        </p>
                    </section>

                    <section>
                        <h2>VI. Ihre Rechte</h2>
                        <p>
                            Soweit personenbezogene Daten verarbeitet werden, haben Sie gegenüber dem
                            Verantwortlichen das Recht auf Auskunft (Art. 15 DSGVO), Berichtigung
                            (Art. 16 DSGVO), Löschung (Art. 17 DSGVO), Einschränkung der Verarbeitung
                            (Art. 18 DSGVO) sowie Widerspruch gegen die Verarbeitung (Art. 21 DSGVO).
                            Wenden Sie sich dazu an den Datenschutzbeauftragten oder an die oben genannte
                            Kontaktadresse.
                        </p>
                        <p>
                            Sie haben außerdem das Recht, sich bei der zuständigen Datenschutz-Aufsichtsbehörde zu
                            beschweren: [zuständige Aufsichtsbehörde].
                        </p>
                    </section>
                </div>
            </div>
        </div>
    );

};

export default PrivacyPolicyPage;
