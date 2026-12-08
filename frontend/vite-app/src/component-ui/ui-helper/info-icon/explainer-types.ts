import type React from "react";
import {TranslationLocale} from "../../../translation-handler/translations.ts";


export interface ExplainerEntry {
    title: string;
    body: React.ReactNode;
}

/** One explainer in every supported language. */
export type LocalizedExplainer = Record<TranslationLocale, ExplainerEntry>;
