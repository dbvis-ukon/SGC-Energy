import React from "react";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";

export const LocaleSwitcher: React.FC = () => {
    const {t, tl, locale, setLocale} = useTranslationContext();

    return (
        <>
            <div style={{display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '4px 16px',}}>
                <span style={{fontWeight: 'bold', fontSize: '28px', marginLeft: '5px', marginRight: '5px'}}>
                    <button
                        onClick={() => setLocale(locale === "de-DE" ? "en-US" : "de-DE")}
                        title={t(tl.header.switch_locale)}
                        style={{
                            height: "100%",
                            border: "none",
                            background: "transparent",
                            cursor: "pointer",
                        }}
                    >
                        {locale === "de-DE" ? "🇩🇪" : "🇬🇧"}
                    </button>
                </span>
            </div>
        </>

    );
};