# Configuration Files

> **Files:** `vite.config.ts`, `tsconfig.json`, `tsconfig.app.json`, `tsconfig.node.json`, `eslint.config.js`, `package.json`
> **Purpose:** Build tooling, TypeScript configuration, linting rules, and dependency management.

---

## vite.config.ts

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
    plugins: [react(), tailwindcss()],
    server: {
        port: 5173,
        proxy: {
            '/api': {
                target: 'http://localhost:8000',
                changeOrigin: true,
            },
        },
    },
})
```

### Plugins

| Plugin | Purpose |
|--------|---------|
| `@vitejs/plugin-react` | React Fast Refresh (HMR), JSX transform |
| `@tailwindcss/vite` | Tailwind CSS v4 integration (replaces PostCSS plugin) |

### Dev Server

| Setting | Value | Description |
|---------|-------|-------------|
| `port` | `5173` | Dev server port |
| `proxy./api.target` | `http://localhost:8000` | Backend server URL |
| `proxy./api.changeOrigin` | `true` | Changes the `Origin` header to match the target |

**How the proxy works:**
- Frontend makes request to `http://localhost:5173/api/health`
- Vite intercepts the `/api` prefix
- Forwards the request to `http://localhost:8000/api/health`
- Returns the backend's response to the frontend
- Eliminates CORS issues during development

---

## TypeScript Configuration

### tsconfig.json (Root)

Project references file — doesn't contain compiler options, just references:

```json
{
    "files": [],
    "references": [
        { "path": "./tsconfig.app.json" },
        { "path": "./tsconfig.node.json" }
    ]
}
```

This enables composite builds where the app and node configs are compiled separately.

### tsconfig.app.json (Application Code)

Applies to everything in `src/`.

| Option | Value | Purpose |
|--------|-------|---------|
| `target` | `ES2022` | Output modern JavaScript |
| `useDefineForClassFields` | `true` | Standard class field semantics |
| `lib` | `["ES2022", "DOM", "DOM.Iterable"]` | Available APIs (ES2022 + browser DOM) |
| `module` | `ESNext` | ESM modules |
| `types` | `["vite/client"]` | Vite-specific type definitions (import.meta.env, etc.) |
| `skipLibCheck` | `true` | Skip type checking of `.d.ts` files for performance |
| `moduleResolution` | `bundler` | Vite-compatible module resolution |
| `allowImportingTsExtensions` | `true` | Allow `import './App.tsx'` with extension |
| `verbatimModuleSyntax` | `true` | Enforce `import type` for type-only imports |
| `moduleDetection` | `force` | Treat all files as modules |
| `noEmit` | `true` | Don't emit JS files (Vite handles build) |
| `jsx` | `react-jsx` | Automatic JSX runtime (no `import React` needed) |
| **Linting** | | |
| `strict` | `true` | Enable all strict type checks |
| `noUnusedLocals` | `true` | Error on unused variables |
| `noUnusedParameters` | `true` | Error on unused parameters |
| `erasableSyntaxOnly` | `true` | Only allow type syntax that can be erased |
| `noFallthroughCasesInSwitch` | `true` | Error on switch fallthrough |
| `noUncheckedSideEffectImports` | `true` | Check side-effect imports |

### tsconfig.node.json (Build Tooling)

Applies to `vite.config.ts` only.

| Option | Value | Purpose |
|--------|-------|---------|
| `target` | `ES2023` | Node.js target for build scripts |
| `lib` | `["ES2023"]` | No DOM (not needed for config files) |
| `types` | `["node"]` | Node.js type definitions |

All other options mirror the app config (strict, noUnusedLocals, etc.).

---

## eslint.config.js

Uses ESLint flat config format (ESLint v9):

```javascript
import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import tseslint from 'typescript-eslint'
import { defineConfig, globalIgnores } from 'eslint/config'

export default defineConfig([
    globalIgnores(['dist']),
    {
        files: ['**/*.{ts,tsx}'],
        extends: [
            js.configs.recommended,
            tseslint.configs.recommended,
            reactHooks.configs.flat.recommended,
            reactRefresh.configs.vite,
        ],
        languageOptions: {
            ecmaVersion: 2020,
            globals: globals.browser,
        },
    },
])
```

### Configuration Breakdown

| Setting | Value | Purpose |
|---------|-------|---------|
| **Ignores** | `dist` | Skip the build output directory |
| **Files** | `**/*.{ts,tsx}` | Only lint TypeScript files |
| **js.configs.recommended** | ESLint base | Core JavaScript rules |
| **tseslint.configs.recommended** | TypeScript ESLint | Type-aware linting rules |
| **reactHooks.configs.flat.recommended** | React Hooks | Rules of Hooks, exhaustive deps |
| **reactRefresh.configs.vite** | React Refresh | Ensure components are HMR-compatible |
| **ecmaVersion** | `2020` | Support modern JS syntax |
| **globals.browser** | Global vars | `window`, `document`, etc. |

---

## package.json

### Scripts

| Script | Command | Description |
|--------|---------|-------------|
| `dev` | `vite` | Start dev server with HMR |
| `build` | `tsc -b && vite build` | Type check then build for production |
| `lint` | `eslint .` | Run ESLint on all files |
| `preview` | `vite preview` | Serve production build locally |

### Dependencies (Runtime)

| Package | Version | Purpose |
|---------|---------|---------|
| `react` | `^19.2.0` | UI library (React 19 with concurrent features) |
| `react-dom` | `^19.2.0` | DOM rendering |
| `react-router-dom` | `^7.13.0` | Client-side routing with `BrowserRouter` |
| `@tanstack/react-query` | `^5.90.20` | Server state management, polling, caching |
| `axios` | `^1.13.4` | HTTP client for API calls |
| `tailwindcss` | `^4.1.18` | Utility-first CSS framework (v4) |
| `@tailwindcss/vite` | `^4.1.18` | Tailwind CSS Vite plugin |

### DevDependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `vite` | `^7.2.4` | Build tool and dev server |
| `@vitejs/plugin-react` | `^5.1.1` | React HMR and JSX transform |
| `typescript` | `~5.9.3` | TypeScript compiler |
| `@types/react` | `^19.2.5` | React type definitions |
| `@types/react-dom` | `^19.2.3` | React DOM type definitions |
| `@types/node` | `^24.10.1` | Node.js type definitions |
| `eslint` | `^9.39.1` | Linter |
| `@eslint/js` | `^9.39.1` | ESLint JavaScript config |
| `typescript-eslint` | `^8.46.4` | TypeScript ESLint integration |
| `eslint-plugin-react-hooks` | `^7.0.1` | React Hooks linting rules |
| `eslint-plugin-react-refresh` | `^0.4.24` | React Refresh linting |
| `globals` | `^16.5.0` | Global variable definitions for ESLint |

### Project Settings

```json
{
    "name": "frontend",
    "private": true,
    "version": "0.0.0",
    "type": "module"
}
```

- `private: true` — Prevents accidental npm publish
- `type: "module"` — Uses ESM imports/exports
