# SourcesPage (dir)

The literature the scenario editor and the retrofit calculator are based on, grouped by category. The entries are a
hand-picked subset of `Literatur.bib`, kept as TypeScript so no BibTeX parser is needed; `id` is the BibTeX key.

To add a source, append it to `SOURCES` in `sources.ts` with authors as `"Last, First"` (institutions in braces as in BibTeX, `"{Stadt Konstanz, Amt …}"`);
the page sorts each category by first author, then year. For a new category, add it to `SOURCE_CATEGORIES` (the order
there is the display order) and its heading as `cat_<category>` under `sources` in `translations.ts`.

## Files

| File                                   | Content                                                          |
|----------------------------------------|------------------------------------------------------------------|
| [`SourcesPage.tsx`](./SourcesPage.tsx) | The page: one section per category, sources numbered throughout. |
| [`sources.ts`](./sources.ts)           | Source type, categories with their headings, and the sources.    |
| [`Sources.css`](./Sources.css)         | Styles of the page.                                              |
