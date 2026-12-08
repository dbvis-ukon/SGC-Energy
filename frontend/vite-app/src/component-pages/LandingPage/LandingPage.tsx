import React, {useState} from "react";

import {useLayout} from "../../component-ui/flex-layout/flex-layout-context/layout-hooks.ts";
import {LayoutTab} from "../../component-ui/flex-layout/flex-layout-context/layout-tabs.ts";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";
import {Button} from "antd";

import "./Landing.css";

import scenarioImg from "../../assets/screenshots/sgc-energy-demonstrator-ui.jpg";
import retrofitImg from "../../assets/screenshots/sgc-energy-sanierungsrechner-ui.jpg";
import {Ext, ProjectMail, TabLink} from "../../component-ui/ui-helper/links/Links.tsx";


const LandingPage: React.FC = () => {
    const {switchToTab} = useLayout();
    const {t, tl} = useTranslationContext()

    const handleRetrofitSwitch = (): void => {
        switchToTab(LayoutTab.RetrofitCalculator);
    }

    const [isSwitching, setIsSwitching] = useState<boolean>(false);

    const waitForNextPaint = (): Promise<void> =>
        new Promise(resolve => {
            requestAnimationFrame(() => resolve());
        });

    const handleMapSwitch = async (): Promise<void> => {
        setIsSwitching(true);
        await waitForNextPaint(); // make sure the spinner actually paints before the blocking deck.gl init runs

        switchToTab(LayoutTab.ScenarioMap);

        setTimeout(() => {
            setIsSwitching(false);
        }, 1000);
    };


    const DATA_RETRIEVED = "16.10.2026";


// ── Inside the component, before `return` ──

    const dataSources = [
        {
            key: "lgl",
            name: "Landesamt für Geoinformation und Landentwicklung Baden-Württemberg (LGL)",
            url: "https://www.lgl-bw.de/Produkte/Open-Data/index.html",
            descr: t(tl.homepage.source_lgl_descr),
            datasets: [
                {
                    label: t(tl.homepage.ds_alkis_plots),
                    url: "https://www.lgl-bw.de/Produkte/Liegenschaftskataster/ALKIS/"
                },
                {
                    label: t(tl.homepage.ds_alkis_boundaries),
                    url: "https://opengeodata.lgl-bw.de/#/(sidenav:product/alkisvg)"
                },
                {label: t(tl.homepage.ds_lod2), url: "https://opengeodata.lgl-bw.de/#/(sidenav:product/lod2)"},
            ],
        },
        {
            key: "energieatlas",
            name: "Energieatlas Baden-Württemberg (LUBW)",
            url: "https://www.energieatlas-bw.de/",
            descr: t(tl.homepage.source_energieatlas_descr),
            datasets: [
                {
                    label: t(tl.homepage.ds_heat_demand),
                    url: "https://www.energieatlas-bw.de/waerme/waermebedarf/karten?activeLayer=waermebedarf-gebiet"
                },
                {
                    label: t(tl.homepage.ds_solar),
                    url: "https://www.energieatlas-bw.de/sonne/gebaeude/karten?activeLayer=solarkataster"
                },
            ],
        },
        {
            key: "konstanz",
            name: "Offene Daten Konstanz",
            url: "https://offenedaten-konstanz.de/",
            descr: t(tl.homepage.source_konstanz_descr),
            datasets: [
                {
                    label: t(tl.homepage.ds_districts),
                    url: "https://offenedaten-konstanz.de/dataset/kleinr-umige-gliederung"
                },
            ],
        },
        {
            key: "osm",
            name: "OpenStreetMap",
            url: "https://www.openstreetmap.org",
            descr: t(tl.homepage.source_osm_descr),
            datasets: [
                {label: t(tl.homepage.ds_osm_map), url: "https://www.openstreetmap.org/#map=17/47.658320/9.172651"},
            ],
            attribution: {label: t(tl.homepage.osm_attribution), url: "https://www.openstreetmap.org/copyright"},
        },
    ];

    return (
        <div className="lp-page-wrapper">
            <div className="lp-wrapper">
                <div className="lp-inner">

                    {/* ── Hero ── */}
                    <section className="lp-hero">
                        <p className="lp-eyebrow">{t(tl.homepage.title)}</p>
                        <h1 className="lp-headline mt-1">{t(tl.header.subtitle)}</h1>
                        <p className="lp-subline">
                            {t(tl.homepage.project_descr_pre)}
                            <Ext href="https://smart-green-city-konstanz.de/Energieplanung" variant="highlight">
                                {t(tl.homepage.project_descr_highlight)}
                            </Ext>
                            {t(tl.homepage.project_descr_post)}
                        </p>
                    </section>

                    {/* ── Feature columns ── */}
                    <section className="lp-feature-columns mt-5">
                        <div className="lp-feature-column">
                            <div className="lp-feature">
                                <span className="lp-feature-label">
                                    {t(tl.homepage.label_scenario)}
                                </span>
                                <p>
                                    {t(tl.homepage.scenario)}
                                </p>
                                <div className="mt-2">
                                <span style={{cursor: isSwitching ? "wait" : undefined, display: "inline-block"}}>
                                    <Button
                                        type="primary"
                                        size="large"
                                        loading={isSwitching}
                                        onClick={handleMapSwitch}
                                        className="lp-btn"
                                        style={isSwitching ? {pointerEvents: "none"} : undefined}
                                    >
                                        {t(tl.scenario.title)} →
                                    </Button>
                                </span>
                                </div>
                            </div>
                            <figure className="lp-img-wrapper">
                                <div className={`lp-img-box lp-img-clickable${isSwitching ? " is-loading" : ""}`}
                                     onClick={isSwitching ? undefined : handleMapSwitch}>
                                    <img
                                        src={scenarioImg}
                                        alt={t(tl.homepage.scenario_img_alt)}
                                        className="lp-img"
                                        loading="lazy"
                                        width={1600}
                                        height={900}
                                    />
                                    <figcaption className="lp-img-caption">
                                        {t(tl.homepage.scenario_img_caption)}
                                    </figcaption>
                                </div>
                            </figure>
                        </div>
                        <div className="lp-feature-column">
                            <div className="lp-feature">
                                <span className="lp-feature-label">
                                    {t(tl.homepage.label_retrofit)}
                                </span>
                                <p>
                                    {t(tl.homepage.retrofit)}
                                </p>
                                <div className="mt-2">
                                    <Button type="primary" size="large" onClick={handleRetrofitSwitch}
                                            className="lp-btn">
                                        {t(tl.retroFitSelector.short_title)} →
                                    </Button>
                                </div>
                            </div>
                            <figure className="lp-img-wrapper">
                                <div className={`lp-img-box lp-img-clickable${isSwitching ? " is-loading" : ""}`}
                                     onClick={isSwitching ? undefined : handleMapSwitch}>
                                    <img
                                        src={retrofitImg}
                                        alt={t(tl.homepage.retrofit_img_alt)}
                                        className="lp-img"
                                        loading="lazy"
                                        width={1600}
                                        height={900}
                                    />
                                    <figcaption className="lp-img-caption">
                                        {t(tl.homepage.retrofit_img_caption)}
                                    </figcaption>
                                </div>
                            </figure>
                        </div>
                    </section>

                    {/* ── Data sources ── */}
                    <section className="lp-section mt-5">
                        <p className="lp-eyebrow">{t(tl.homepage.sources_title)}</p>
                        <p className="lp-subline">
                            {t(tl.homepage.sources_intro)}
                            {t(tl.homepage.sources_link_pre)}
                            <TabLink tab={LayoutTab.Sources}>{t(tl.homepage.sources_link)}</TabLink>
                            {t(tl.homepage.sources_link_post)}
                        </p>

                        <div className="lp-source-grid">
                            {dataSources.map((src) => (
                                <article key={src.key} className="lp-source-card">
                                    <h3 className="lp-source-name">
                                        <Ext href={src.url} variant="heading">{src.name}</Ext>
                                    </h3>
                                    <p className="lp-source-descr">{src.descr}</p>
                                    {src.datasets.length > 0 && (
                                        <ul className="lp-source-datasets">
                                            {src.datasets.map((ds) => (
                                                <li key={ds.url}>
                                                    <Ext href={ds.url}>{ds.label}</Ext>
                                                </li>
                                            ))}
                                        </ul>
                                    )}
                                    {src.attribution && (
                                        <p className="lp-source-attribution">
                                            <Ext href={src.attribution.url}>{src.attribution.label}</Ext>
                                        </p>
                                    )}
                                </article>
                            ))}
                        </div>

                        <p className="lp-source-meta">
                            {t(tl.homepage.data_retrieved)} {DATA_RETRIEVED} · {t(tl.homepage.license_note)}
                        </p>
                    </section>

                    {/* ── Accuracy disclaimer ── */}
                    <section className="lp-notice mt-5">
                        <p className="lp-notice-title">{t(tl.homepage.accuracy_title)}</p>
                        <p>{t(tl.homepage.accuracy_estimates)}</p>
                        <p>{t(tl.homepage.accuracy_sources)}</p>
                        <p>{t(tl.homepage.accuracy_use)}</p>
                    </section>

                    {/* ── Contact ── */}
                    <section className="lp-hero mt-5">
                        <p className="lp-line">
                            {t(tl.homepage.email_invite)}{" "}
                            <ProjectMail subject="[SGC-Energy Webseite]"/>
                        </p>
                    </section>

                </div>
            </div>
        </div>
    );


};


export default LandingPage;