# translation-handler (dir)

All visible texts in German (`de-DE`, the default) and English (`en-US`), and the context that picks the active one.

Texts are looked up by a typed path instead of a plain string, so a missing or misspelled key fails to compile:

```tsx
const {t, tl} = useTranslationContext();
t(tl.retroFitSelector.title)   // "Sanierungsrechner (Prototyp)"
```

To add a text, add the key to the same category in both languages in `translations.ts`.

## Files

| File                                                   | Content                                                                                                                                                                                                                          |
|--------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`translations.ts`](./translations.ts)                 | `translationLookup` with all texts, grouped into categories (header, homepage, scenario, retrofit, units, ...). At the end it builds `tl`, a mirror of the German texts whose values are their own paths (`"units.euro"`), and the `TranslationPath` type. |
| [`translation-context.tsx`](./translation-context.tsx) | `TranslationProvider` and `useTranslationContext`: the active locale and `setLocale`, `t` to resolve a path (falls back to the path itself), and helpers to format and parse numbers in the locale's style (`1.234,5` vs. `1,234.5`). |
