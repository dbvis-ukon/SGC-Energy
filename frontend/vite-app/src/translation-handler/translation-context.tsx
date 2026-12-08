import React, {createContext, useCallback, useContext, useEffect, useState} from "react";
import {
    PathBuilder,
    tl,
    TranslationCategory,
    TranslationLocale,
    translationLookup,
    TranslationPath
} from "./translations.ts";


interface TranslationContextType {
    locale: TranslationLocale;
    setLocale: (locale: TranslationLocale) => void;
    t: (path: TranslationPath) => string
    /**
     * Static path builder object.
     * Pass the result into `t()` for resolution.
     * Actual translation values live in `translationLookup` in translations.ts.
     *
     * @example
     *   t(tl.units.euro)           // → "€"  (in de-DE)
     *   t(tl.measureLabels.roof)   // → "Dach / Oberste Geschossdecke"
     */
    tl: PathBuilder<typeof translationLookup["de-DE"]>,
    numberFormatHelper: (value: string | number | undefined, decimals?: number, locale?: TranslationLocale) => string;
    /**
     * Inverse of numberFormatHelper: parses a locale-formatted string (e.g. "1.234,5" in de-DE)
     * back into a number. Needed because InputNumber's formatter/parser pair must be exact
     * inverses of each other — a plain parseFloat misreads the locale's group/decimal separators.
     */
    numberParseHelper: (value: string | undefined, locale?: TranslationLocale) => number;
}


// Create the context
const TranslationContext = createContext<TranslationContextType | undefined>(undefined);

// Create the Provider component
export const TranslationProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {

    const [locale, setLocale] = useState<TranslationLocale>("de-DE");

    // keep <html lang> in sync with the UI language (screen readers, browser translation, hyphenation);
    // index.html starts with "de", matching the default locale above
    useEffect(() => {
        document.documentElement.lang = locale.split("-")[0];
    }, [locale]);

    const t = useCallback((path: TranslationPath): string => {
        const [category, key] = path.split(".") as [TranslationCategory, string];
        const categoryMap = translationLookup[locale][category] as Record<string, string>;
        return categoryMap[key] ?? path;
    }, [locale]);

    const numberFormatHelper = (
        value: string | number | undefined,
        decimals: number = 3,
        newLocale: TranslationLocale = locale
    ): string => {
        return parseFloat(
            Number(value ?? 0)
                .toFixed(decimals)
        ).toLocaleString(newLocale, {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals,
        });
    }

    const numberParseHelper = (
        value: string | undefined,
        newLocale: TranslationLocale = locale
    ): number => {
        if (!value) return 0;
        const parts = new Intl.NumberFormat(newLocale).formatToParts(1234.5);
        const group = parts.find(p => p.type === 'group')?.value;
        const decimal = parts.find(p => p.type === 'decimal')?.value ?? '.';
        const normalized = (group ? value.split(group).join('') : value).split(decimal).join('.');
        return parseFloat(normalized) || 0;
    }


    return (
        <TranslationContext.Provider value={{
            locale,
            setLocale,
            t,
            tl,
            numberFormatHelper,
            numberParseHelper
        }}>
            {children}
        </TranslationContext.Provider>
    );
};

// Custom hook for easy access
export const useTranslationContext = () => {
    const context = useContext(TranslationContext);
    if (!context) {
        throw new Error("useTranslationContext must be used within the TranslationProvider");
    }
    return context;
};