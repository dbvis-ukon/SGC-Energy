# vite-app (dir)

The React + TypeScript app. Uses antd for UI components, deck.gl for the map, d3 for charts and flexlayout-react for
the tab layout. Dependencies are managed with **yarn** (use `yarn install`, not `npm install`, which would create a
second lockfile).

| Command      | What it does                                     |
|--------------|--------------------------------------------------|
| `yarn dev`   | Dev server with hot reloading (what Docker runs) |
| `yarn build` | Type-check (`tsc -b`) and build into `dist/`     |
| `yarn lint`  | Run ESLint                                       |

## Sub-directories

| Directory             | Content                                                                       |
|-----------------------|-------------------------------------------------------------------------------|
| [`src/`](./src)       | All source code                                                               |
| [`public/`](./public) | Files served as-is from the root URL (`favicon.svg` is the browser icon) |

## Files

| File                                         | Content                                                                                                                                                                                                                     |
|----------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`index.html`](./index.html)                 | Page shell: title, icon and the `#root` element that `src/main.tsx` renders into.                                                                                                                                           |
| [`vite.config.ts`](./vite.config.ts)         | Vite setup: React, Tailwind and SVGR (import SVGs as components). Dev server host and port come from `docker-compose.yml`, and it proxies `/api/opt` and `/api/backend` to the containers. |
| [`package.json`](./package.json)             | Dependencies (exact versions) and the scripts above. Tracked with Git LFS.                                                                                                                                                  |
| [`yarn.lock`](./yarn.lock)                   | Lockfile, update it only through yarn.                                                                                                                                                                                      |
| [`eslint.config.js`](./eslint.config.js)     | Lint rules: TypeScript and React hooks rules, unused imports as warnings.                                                                                                                                                   |
| [`tsconfig.json`](./tsconfig.json)           | Only points to the two configs below.                                                                                                                                                                                       |
| [`tsconfig.app.json`](./tsconfig.app.json)   | Strict TypeScript settings for the browser code in `src/`.                                                                                                                                                                  |
| [`tsconfig.node.json`](./tsconfig.node.json) | Same settings for code that runs in Node, mainly `vite.config.ts`.                                                                                                                                                          |
| `.gitignore`                                 | Keeps `node_modules`, `dist` and logs out of git.                                                                                                                                                                           |

## Conventions

### 🛠️ Variable & Identifier Naming

JavaScript/TypeScript follows consistent conventions for naming variables, functions, and types:

#### Use `lowerCamelCase` for:
Variables, function names, constants (unless fully capitalized), and object keys
  ```ts
  const mapLayer = getLayerConfig();
  let userId = 42;
  function fetchData() { ... }
  ```

#### Use `PascalCase` for:
Class names, React components, and TypeScript types/interfaces
  ```ts
  class NetworkManager { ... }
  interface UserSettings { ... }
  const MyComponent = () => { ... };
  ```


### 📁 File & Directory Naming Conventions

This project follows standard React + TypeScript naming conventions for clarity and consistency:

#### Directories
Use **kebab-case** for all folder names
  ```
  context-handlers/, base-vis/, ui-layout/
  ```

#### React Components
Use **PascalCase** (`UpperCamelCase`) for files that export a React component
  ```
  App.tsx, HeaderMenu.tsx, MainLayout.tsx
  ```

#### ️Hooks, Context, Utilities
Use **kebab-case** for non-component files (Contexts, hooks, config, helpers, layer logic, etc.)
  ```
  ...-context.tsx, ...-helper.ts, ...-config.ts
  ```

#### Type Declarations
Use **kebab-case** for type or interface declaration files
  ```
  custom-types.d.ts
  ```

This structure helps distinguish between components and supporting logic, and keeps things predictable as the project scales.