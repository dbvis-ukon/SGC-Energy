import React from "react";

import "./Sources.css";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";
import {TranslationLocale} from "../../translation-handler/translations.ts";
import {SOURCE_CATEGORIES, SourceCategory, SOURCES, SourceType} from "./sources.ts";
import {Ext} from "../../component-ui/ui-helper/links/Links.tsx";


const EN_ORDINAL_SUFFIX: Partial<Record<Intl.LDMLPluralRule, string>> = {one: "st", two: "nd", few: "rd"};

/** Formats n as an ordinal: "2nd" in English, "2." otherwise. */
const formatOrdinal = (n: number, locale: TranslationLocale): string => {
    if (!locale.startsWith("en")) return `${n}.`;
    const rule = new Intl.PluralRules(locale, {type: "ordinal"}).select(n);
    return `${n}${EN_ORDINAL_SUFFIX[rule] ?? "th"}`;
};

/** Returns the name without its braces if it is an institution ("{...}"), else null. */
const institutionName = (author: string): string | null =>
    author.startsWith("{") && author.endsWith("}") ? author.slice(1, -1) : null;

/** Shortens "Last, First-Second Middle" to "Last, F.-S. M."; "{Institution}" stays verbatim. */
const formatAuthor = (author: string): string => {
    const institution = institutionName(author);
    if (institution) return institution;
    const [last, first] = author.split(", ");
    if (!first) return last;
    const initials = first.split(/\s+/)
        .map(name => name.split("-").map(part => `${part[0]}.`).join("-"))
        .join(" ");
    return `${last}, ${initials}`;
};

/** Formats "Journal volume(number), pages", leaving out missing parts. */
const formatJournal = (source: SourceType): string => {
    const issue = `${source.volume ?? ""}${source.number ? `(${source.number})` : ""}`;
    return [`${source.journal}${issue ? ` ${issue}` : ""}`, source.pages].filter(Boolean).join(", ");
};

/** Renders text with markdown links "[label](url)" as anchors. */
const renderLinks = (text: string): React.ReactNode[] =>
    text.split(/(\[[^\]]+]\([^)]+\))/).map((part, i) => {
        const match = part.match(/^\[([^\]]+)]\(([^)]+)\)$/);
        return match ? <Ext key={i} href={match[2]}>{match[1]}</Ext> : part;
    });

/** Sorts by first author, then year, then title. */
const compareSources = (a: SourceType, b: SourceType): number =>
    sortName(a).localeCompare(sortName(b), "de") || a.year - b.year || a.title.localeCompare(b.title, "de");

/** First author's name for sorting, without institution braces. */
const sortName = (source: SourceType): string => institutionName(source.authors[0]) ?? source.authors[0];

/** Renders one source as a formatted reference entry. */
const SourceEntry: React.FC<{ source: SourceType }> = ({source}) => {
    const {t, tl, locale} = useTranslationContext()
    const publication = [source.publisher, source.address].filter(Boolean).join(", ");

    return (
        <li id={source.id}>
            {source.authors.map(formatAuthor).join("; ")} ({source.year}): <i>{source.title}</i>.
            {source.type && <> {source.type}.</>}
            {source.journal && <> {formatJournal(source)}.</>}
            {source.edition && <> {formatOrdinal(source.edition, locale)} {t(tl.sources.edition)}</>}
            {source.version && <> Version {source.version}.</>}
            {publication && <> {publication}.</>}
            {source.url && <> <Ext href={source.url} variant="url">{source.url}</Ext></>}
            {source.accessed && <> ({t(tl.sources.accessed)} {new Date(source.accessed).toLocaleDateString(locale, {day: "2-digit", month: "2-digit", year: "numeric"})})</>}
            {source.url && "."}
            {source.attribution && <> {renderLinks(source.attribution)}.</>}
        </li>
    );
};

const SourcesPage: React.FC = () => {

    const {t, tl} = useTranslationContext()

    const groups = (Object.keys(SOURCE_CATEGORIES) as SourceCategory[])
        .map(category => ({category, sources: SOURCES.filter(s => s.category === category).sort(compareSources)}))
        .filter(g => g.sources.length > 0);

    let counter = 0;

    return (
        <div className="sources-page-wrapper">
            <div className="sources-wrapper">
                <div className="sources-content">
                    <h1>{t(tl.sources.title)}</h1>

                    {groups.map(({category, sources}) => {
                        const start = counter + 1;
                        counter += sources.length;
                        return (
                            <section key={category}>
                                <h2>{t(SOURCE_CATEGORIES[category])}</h2>
                                <ol start={start}>
                                    {sources.map(s => <SourceEntry key={s.id} source={s}/>)}
                                </ol>
                            </section>
                        );
                    })}
                </div>
            </div>
        </div>
    );
};

export default SourcesPage;
