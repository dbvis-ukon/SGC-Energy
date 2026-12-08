import React from "react";

import {TranslationPath} from "../../../translation-handler/translations.ts";
import {useTranslationContext} from "../../../translation-handler/translation-context.tsx";
import {ExplainerInfoText} from "./ExplainerInfo.tsx";
import {termExplainers} from "./texts/term-explainers.ts";


type InfoTextProps = React.ComponentProps<typeof ExplainerInfoText>;

interface ExplainerTermProps {
    term: TranslationPath;
    placement?: InfoTextProps["placement"];
    display?: InfoTextProps["display"];
}

// Translated term with a pop-up if termExplainers maps it; underlined by default.
export const ExplainerTerm: React.FC<ExplainerTermProps> = ({term, placement, display = "underline"}) => {
    const {t} = useTranslationContext();
    const info = termExplainers[term];

    return info
        ? <ExplainerInfoText info={info} placement={placement} display={display}>{t(term)}</ExplainerInfoText>
        : <>{t(term)}</>;
};
