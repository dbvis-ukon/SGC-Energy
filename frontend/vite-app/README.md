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