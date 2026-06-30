import React, {useEffect} from "react";

import {TabNode} from "flexlayout-react";
import {useLayout} from "../../component-ui/flex-layout/flex-layout-context/LayoutManagerContext.tsx";
import {useTranslationContext} from "../../translation-handler-context/translation-context.tsx";

import "./PrivacyPolicy.css";
import {Skeleton} from "antd";

interface PrivacyPolicyWidgetProps {
    currNode: TabNode; // Define the type of the parameter you want to pass
}

const PrivacyPolicyPage: React.FC<PrivacyPolicyWidgetProps> = ({
    currNode
}) => {

    const { changeName } = useLayout();
    const { t, tl } = useTranslationContext()

    useEffect(() => {
        changeName(currNode.getId(), t(tl.privacy_policy.title));
    }, [t]);

    return (
        <div className="privacy-policy-page-wrapper">
            <div className="privacy-policy-wrapper">
                <div className="privacy-policy-content">
                    <h1>{t(tl.privacy_policy.title)}</h1>

                    <section>
                        <h2>Name und Anschrift des Datenschutzbeauftragten</h2>
                        <Skeleton>
                            <p>
                                Der Datenschutzbeauftragte des Verantwortlichen ist erreichbar unter:{" "}

                                    <a href="mailto:dsgvo@[mail address]">dsgvo@[mail address]</a>

                            </p>
                        </Skeleton>
                        <p>
                            Verantwortlicher im Sinne der Datenschutzgesetze, insbesondere der EU-Datenschutzgrundverordnung (DSGVO), ist:
                        </p>
                        <p>
                            [Vollständige Adresse]<br />
                            Inhaltliche Verantwortung: [Name]
                        </p>
                    </section>

                    <section>
                        <h2>Ihre Betroffenenrechte</h2>
                        <p>
                            Unter den angegebenen Kontaktdaten unseres Datenschutzbeauftragten können Sie jederzeit folgende Rechte ausüben:
                        </p>
                        <ul>
                            <li>Auskunft über Ihre bei uns gespeicherten Daten und deren Verarbeitung (Art. 15 DSGVO),</li>
                            <li>Berichtigung unrichtiger personenbezogener Daten (Art. 16 DSGVO),</li>
                            <li>Löschung Ihrer bei uns gespeicherten Daten (Art. 17 DSGVO),</li>
                            <li>Einschränkung der Datenverarbeitung, sofern wir Ihre Daten aufgrund gesetzlicher Pflichten noch nicht löschen dürfen (Art. 18 DSGVO),</li>
                            <li>Widerspruch gegen die Verarbeitung Ihrer Daten bei uns (Art. 21 DSGVO) und</li>
                            <li>Datenübertragbarkeit, sofern Sie in die Datenverarbeitung eingewilligt haben oder einen Vertrag mit uns abgeschlossen haben (Art. 20 DSGVO).</li>
                        </ul>
                        <p>
                            Sofern Sie uns eine Einwilligung erteilt haben, können Sie diese jederzeit mit Wirkung für die Zukunft widerrufen.
                        </p>
                        <p>
                            Sie können sich jederzeit mit einer Beschwerde an eine Aufsichtsbehörde wenden, z. B. an die zuständige Aufsichtsbehörde des Bundeslands Ihres Wohnsitzes oder an die für uns als verantwortliche Stelle zuständige Behörde.
                        </p>
                        <p>
                            Eine Liste der Aufsichtsbehörden (für den nichtöffentlichen Bereich) mit Anschrift finden Sie unter:{" "}
                            <a href="https://www.bfdi.bund.de/DE/Infothek/Anschriften_Links/anschriften_links-node.html" target="_blank" rel="noopener noreferrer">
                                bfdi.bund.de
                            </a>.
                        </p>
                    </section>

                    <section>
                        <h2>Erfassung allgemeiner Informationen beim Besuch unserer Website</h2>
                        <h3>Art und Zweck der Verarbeitung</h3>
                        <p>
                            Wenn Sie auf unsere Website zugreifen, werden automatisch Informationen allgemeiner Natur erfasst.
                            Diese Informationen (Server-Logfiles) beinhalten etwa die Art des Webbrowsers, das verwendete Betriebssystem, den Domainnamen Ihres Internet-Service-Providers, Ihre IP-Adresse und ähnliches.
                        </p>
                        <p>Sie werden insbesondere zu folgenden Zwecken verarbeitet:</p>
                        <ul>
                            <li>Sicherstellung eines problemlosen Verbindungsaufbaus der Website,</li>
                            <li>Sicherstellung einer reibungslosen Nutzung unserer Website,</li>
                            <li>Auswertung der Systemsicherheit und -stabilität sowie</li>
                            <li>zur Optimierung unserer Website.</li>
                        </ul>
                        <p>
                            Wir verwenden Ihre Daten nicht, um Rückschlüsse auf Ihre Person zu ziehen. Informationen dieser Art werden von uns ggfs. anonymisiert statistisch ausgewertet, um unseren Internetauftritt und die dahinterstehende Technik zu optimieren.
                        </p>
                        <h3>Rechtsgrundlage und berechtigtes Interesse</h3>
                        <p>
                            Die Verarbeitung erfolgt gemäß Art. 6 Abs. 1 lit. f DSGVO auf Basis unseres berechtigten Interesses an der Verbesserung der Stabilität und Funktionalität unserer Website.
                        </p>
                        <h3>Empfänger</h3>
                        <p>
                            Empfänger der Daten sind ggf. technische Dienstleister, die für den Betrieb und die Wartung unserer Webseite als Auftragsverarbeiter tätig werden.
                        </p>
                        <h3>Speicherdauer</h3>
                        <p>
                            Die Daten werden gelöscht, sobald diese für den Zweck der Erhebung nicht mehr erforderlich sind.
                            Im Falle der Speicherung in Logfiles ist dies nach spätestens 14 Tagen der Fall. Eine darüberhinausgehende Speicherung ist möglich, wobei die IP-Adressen der Nutzer anonymisiert werden.
                        </p>
                        <h3>Bereitstellung vorgeschrieben oder erforderlich</h3>
                        <p>
                            Die Bereitstellung der vorgenannten personenbezogenen Daten ist weder gesetzlich noch vertraglich vorgeschrieben. Ohne die IP-Adresse ist jedoch der Dienst und die Funktionsfähigkeit unserer Website nicht gewährleistet. Aus diesem Grund ist ein Widerspruch ausgeschlossen.
                        </p>
                    </section>

                    <section>
                        <h2>Cookies</h2>
                        <p>
                            Wie viele andere Webseiten verwenden wir auch so genannte „Cookies" — kleine Textdateien, die auf Ihrem Endgerät gespeichert werden, wenn Sie unsere Webseite besuchen. Sie können einzelne Cookies oder den gesamten Cookie-Bestand löschen. Informationen dazu finden Sie beim Anbieter Ihres Browsers:
                        </p>
                        <ul>
                            <li><a href="https://support.mozilla.org/de/kb/cookies-loeschen-daten-von-websites-entfernen" target="_blank" rel="noopener noreferrer">Mozilla Firefox</a></li>
                            <li><a href="https://support.microsoft.com/de-de/help/17442/windows-internet-explorer-delete-manage-cookies" target="_blank" rel="noopener noreferrer">Internet Explorer</a></li>
                            <li><a href="https://support.google.com/accounts/answer/61416?hl=de" target="_blank" rel="noopener noreferrer">Google Chrome</a></li>
                            <li><a href="https://www.opera.com/de/help" target="_blank" rel="noopener noreferrer">Opera</a></li>
                            <li><a href="https://support.apple.com/kb/PH17191?locale=de_DE&viewlocale=de_DE" target="_blank" rel="noopener noreferrer">Safari</a></li>
                        </ul>

                        <h3>Technisch notwendige Cookies</h3>
                        <h4>Art und Zweck der Verarbeitung</h4>
                        <p>
                            Wir setzen Cookies ein, um unsere Website nutzerfreundlicher zu gestalten. Einige Funktionen unserer Internetseite können ohne den Einsatz von Cookies nicht angeboten werden, da der Browser auch nach einem Seitenwechsel wiedererkannt werden muss. Wir benötigen Cookies insbesondere für:
                        </p>
                        <ul>
                            <li>Übernahme von Spracheinstellungen</li>
                            <li>Merken von Suchbegriffen</li>
                        </ul>
                        <h4>Rechtsgrundlage und berechtigtes Interesse</h4>
                        <p>
                            Die Verarbeitung erfolgt gemäß Art. 6 Abs. 1 lit. f DSGVO auf Basis unseres berechtigten Interesses an einer nutzerfreundlichen Gestaltung unserer Website.
                        </p>
                        <h4>Empfänger</h4>
                        <p>
                            Empfänger der Daten sind ggf. technische Dienstleister, die für den Betrieb und die Wartung unserer Website als Auftragsverarbeiter tätig werden.
                        </p>
                    </section>

                    <section>
                        <h2>SSL-Verschlüsselung</h2>
                        <p>
                            Um die Sicherheit Ihrer Daten bei der Übertragung zu schützen, verwenden wir dem aktuellen Stand der Technik entsprechende Verschlüsselungsverfahren (z. B. SSL) über HTTPS.
                        </p>
                    </section>

                    <section>
                        <h2>Information über Ihr Widerspruchsrecht nach Art. 21 DSGVO</h2>
                        <h3>Einzelfallbezogenes Widerspruchsrecht</h3>
                        <p>
                            Sie haben das Recht, aus Gründen, die sich aus Ihrer besonderen Situation ergeben, jederzeit gegen die Verarbeitung Sie betreffender personenbezogener Daten, die aufgrund Art. 6 Abs. 1 lit. f DSGVO erfolgt, Widerspruch einzulegen; dies gilt auch für ein auf diese Bestimmung gestütztes Profiling im Sinne von Art. 4 Nr. 4 DSGVO.
                        </p>
                        <p>
                            Legen Sie Widerspruch ein, werden wir Ihre personenbezogenen Daten nicht mehr verarbeiten, es sei denn, wir können zwingende schutzwürdige Gründe für die Verarbeitung nachweisen, die Ihre Interessen, Rechte und Freiheiten überwiegen, oder die Verarbeitung dient der Geltendmachung, Ausübung oder Verteidigung von Rechtsansprüchen.
                        </p>
                        <h3>Empfänger eines Widerspruchs</h3>
                        <p>
                            [Kontaktadresse für Widersprüche eintragen]
                        </p>
                    </section>

                    <section>
                        <h2>Änderung unserer Datenschutzbestimmungen</h2>
                        <p>
                            Wir behalten uns vor, diese Datenschutzerklärung anzupassen, damit sie stets den aktuellen rechtlichen Anforderungen entspricht oder um Änderungen unserer Leistungen umzusetzen. Für Ihren erneuten Besuch gilt dann die neue Datenschutzerklärung.
                        </p>
                    </section>

                    <section>
                        <h2>Fragen an den Datenschutzbeauftragten</h2>
                        <p>
                            Wenn Sie Fragen zum Datenschutz haben, schreiben Sie uns bitte eine E-Mail oder wenden Sie sich direkt an die für den Datenschutz verantwortliche Person in unserer Organisation:{" "}
                            <a href="mailto:dsgvo@[mail address]">[Abteilung / Name eintragen]</a>
                        </p>
                    </section>
                </div>
            </div>
        </div>
    );
};

export default PrivacyPolicyPage;