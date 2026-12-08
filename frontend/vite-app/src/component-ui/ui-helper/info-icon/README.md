# info-icon (dir)

Info icons that open a pop-up with an explanation, e.g. of a technical term. The explanations are JSX instead of plain
strings, so they can contain links, lists and bold text.

```tsx
<ExplainerInfoText info="heat_demand">{t(tl.retroFitResult.demand)}</ExplainerInfoText>
```

`variant="warning"` shows an amber warning triangle instead of the grey info icon. With `display="underline"` there is
no icon: the text itself gets a dotted underline and opens the pop-up, which is calmer in labels and charts.

Inside an explanation, `<SeeAlso id="heating_pipes">…</SeeAlso>` links to another explanation; it opens in the same
pop-up with a back button. `<SourcesLink>` closes the pop-up and opens the sources tab. External links use `Ext` from
[`../links`](../links).

For terms that recur across the app, map their translation key to an explainer in `texts/term-explainers.ts` and render
them with `<ExplainerTerm term={tl.measureLabels.heating}/>`: it shows the translated term, dotted-underlined by default, wherever used.

To add an explanation, add a key to the matching group file in [`texts/`](./texts). Each key holds its title and body
for every locale side by side; TypeScript requires all locales. Keys must be unique across all group files.

## Files

| File                                               | Content                                                                                                                                 |
|----------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------|
| [`ExplainerInfo.tsx`](./ExplainerInfo.tsx)         | `ExplainerInfoText` (text followed by the icon, or underlined) and `ExplainerInfoIcon` (the icon alone, for places like form labels or table headers). |
| [`ExplainerTerm.tsx`](./ExplainerTerm.tsx)         | `ExplainerTerm`: a translated term with a pop-up (dotted underline by default) if `termExplainers` maps its translation key.            |
| [`ExplainerInfo.css`](./ExplainerInfo.css)         | Styles of the icon and pop-up.                                                                                                          |
| [`explainer-types.ts`](./explainer-types.ts)       | `ExplainerEntry` (title + body) and `LocalizedExplainer` (one entry per locale).                                                        |
| [`explainer-helpers.tsx`](./explainer-helpers.tsx) | Small components for use inside explanation bodies: `SeeAlso` for links to other explanations, `SourcesLink` to the sources tab.       |
| [`texts/general.tsx`](./texts/general.tsx)         | Explanations of general energy terms used in several tools.                                                                             |
| [`texts/scenario.tsx`](./texts/scenario.tsx)       | Explanations for the scenario map.                                                                                                      |
| [`texts/retrofit.tsx`](./texts/retrofit.tsx)       | Explanations for the retrofit calculator.                                                                                               |
| [`texts/term-explainers.ts`](./texts/term-explainers.ts) | Maps translation keys of recurring terms to explainer keys, used by `ExplainerTerm`.                                              |
| [`texts/index.ts`](./texts/index.ts)               | Merges all groups into `explainers` and derives `ExplainerKey`.                                                                         |
