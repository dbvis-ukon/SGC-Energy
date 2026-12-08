# src (dir)

All source code of the app. `main.tsx` mounts `App.tsx`, which stacks the global providers and renders the page frame
(header, tab layout, footer). Everything the user sees lives in a tab of the flex layout.

Provider order in `App.tsx`, outermost first: static data → semantic scope → building data → graph network data →
translation → flex layout. The data providers sit above everything so the tabs can share their data.

## Sub-directories

| Directory                                         | Content                                                                                       |
|---------------------------------------------------|-----------------------------------------------------------------------------------------------|
| [`component-pages/`](./component-pages)           | Simple pages: home, imprint, privacy policy and the shared page background                    |
| [`component-ui/`](./component-ui)                 | Page frame and tab layout: header, footer, flex layout and small UI helpers                   |
| [`component-vis/`](./component-vis)               | The two tools: scenario map and retrofit calculator, plus shared charts                       |
| [`global-data-handler/`](./global-data-handler)   | Contexts that load and hold the data shared across tabs, and the semantic scope (zoom levels) |
| [`api-handler/`](./api-handler)                   | Request functions and response types for the API                                              |
| [`translation-handler/`](./translation-handler)   | German and English texts and the translation context                                          |
| [`assets/`](./assets)                             | Logos, map icons, backgrounds and screenshots imported by the components                      |
| [`logging/`](./logging)                           | Small timing helper for the console                                                           |

## Files

| File                             | Content                                                                                                                      |
|----------------------------------|------------------------------------------------------------------------------------------------------------------------------|
| [`main.tsx`](./main.tsx)         | Entry point: renders `App` into `#root` in React's `StrictMode` (effects run twice in development).                          |
| [`App.tsx`](./App.tsx)           | Provider stack and page frame, see above.                                                                                    |
| [`index.css`](./index.css)       | Global styles: loads Tailwind and sets the base font and body size.                                                         |
| [`App.css`](./App.css)           | **Unused:** leftover from the Vite template.                                                                      |
| [`vite-env.d.ts`](./vite-env.d.ts) | Type references for Vite and for importing SVGs as React components (`?react`).                                            |
