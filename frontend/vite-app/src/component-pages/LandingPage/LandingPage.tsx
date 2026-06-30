import React, {useEffect, useState} from "react";

import {TabNode} from "flexlayout-react";
import {useLayout} from "../../component-ui/flex-layout/flex-layout-context/LayoutManagerContext.tsx";
import {useTranslationContext} from "../../translation-handler-context/translation-context.tsx";

import "./Landing.css";
import {Button} from "antd";

interface LandingWidgetProps {
    currNode: TabNode; // Define the type of the parameter you want to pass
}

const LandingPage: React.FC<LandingWidgetProps> = ({
                                                       currNode
                                                   }) => {

    const { changeName, switchToTabComponent } = useLayout();
    const { t, tl } = useTranslationContext()

    useEffect(() => {
        changeName(currNode.getId(), t(tl.homepage.title));
    }, [t]);


    // this only works because we hardcode the ids, otherwise we first need to search for the correct TabNode id
    const handleRetrofitSwitch = (): void => {
        switchToTabComponent("1")
    }

    const [isSwitching, setIsSwitching] = useState<boolean>(false);

    const waitForNextPaint = (): Promise<void> =>
        new Promise(resolve => {
            requestAnimationFrame(() => resolve());
        });

    const handleMapSwitch = async (): Promise<void> => {
        setIsSwitching(true);
        await waitForNextPaint(); // make sure the spinner actually paints before the blocking deck.gl init runs

        switchToTabComponent("2");

        setTimeout(() => {
            setIsSwitching(false);
        }, 1000);
    };


    return (
        <div className="lp-page-wrapper">
            <div className="lp-wrapper">
                <div className="lp-inner">

                    <section className="lp-hero">
                        <p className="lp-eyebrow">{t(tl.homepage.title)}</p>
                        <h1 className="lp-headline mt-1">
                            {/*Wie sieht die Energieversorgung von Morgen aus?*/}
                            {t(tl.header.subtitle)}
                        </h1>
                        <p className="lp-subline">
                            {t(tl.homepage.project_descr_pre)}
                            <strong className="lp-highlight">{t(tl.homepage.project_descr_highlight)}</strong>
                            {t(tl.homepage.project_descr_post)}
                        </p>
                    </section>

                    {/* ── Feature columns ── */}
                    <section className="lp-feature-columns mt-5">
                        <div className="lp-feature-column">
                            <div className="lp-feature">
                                <span className="lp-feature-label">{t(tl.homepage.label_retrofit)}</span>
                                <p>
                                    {t(tl.homepage.retrofit)}
                                </p>
                                <div className="mt-2">
                                    <Button
                                        type="primary"
                                        size="large"
                                        onClick={handleRetrofitSwitch}
                                        className="lp-btn"
                                    >
                                        {t(tl.retroFitSelector.short_title)} →
                                    </Button>
                                </div>
                            </div>
                            <figure className="lp-img-placeholder">
                                <div className="lp-img-box" aria-label="Screenshot placeholder">
                                    <span className="lp-img-caption">Retrofit view</span>
                                </div>
                            </figure>
                        </div>
                        <div className="lp-feature-column">
                            <div className="lp-feature">
                                <span className="lp-feature-label">{t(tl.homepage.label_scenario)}</span>
                                <p>
                                    {t(tl.homepage.scenario)}
                                </p>
                                <div className="mt-2">
                                    <span style={{
                                        cursor: isSwitching ? "wait" : undefined,
                                        display: "inline-block" }}
                                    >
                                        <Button
                                            type="primary"
                                            size="large"
                                            loading={isSwitching}
                                            onClick={handleMapSwitch}
                                            className="lp-btn"
                                            style={isSwitching ? { pointerEvents: "none" } : undefined}
                                        >
                                            {t(tl.scenario.title)} →
                                        </Button>
                                    </span>
                                </div>
                            </div>
                            <figure className="lp-img-placeholder">
                                <div className="lp-img-box" aria-label="Screenshot placeholder">
                                    <span className="lp-img-caption">Scenario view</span>
                                </div>
                            </figure>
                        </div>
                    </section>

                    <section className="lp-hero mt-5">
                        <p className="lp-line">
                            {t(tl.homepage.content_note)} {t(tl.homepage.correctness_note)}
                        </p>
                        <div className="mt-2"/>
                        <p className="lp-line">
                            {t(tl.homepage.email_invite)}{" "}
                            <a  >
                                Email Adresse
                            </a>
                        </p>
                    </section>

                </div>
            </div>
        </div>
    );
};


export default LandingPage;