# Stock Market Opportunity Scout — Frontend

> **Path:** `frontend/`
> **Purpose:** React-based SPA that provides the user interface for the stock scouting pipeline — ticker input, real-time pipeline progress tracking, and interactive results display.
> **Tech Stack:** React 19, TypeScript 5.9, Vite 7, Tailwind CSS v4, React Query v5, React Router v7, Axios

---

## Architecture Overview

### Component Hierarchy

```
App
├── QueryClientProvider (React Query)
└── BrowserRouter (React Router)
    └── Routes
        ├── "/" → HomePage
        │   ├── TickerInput
        │   └── Disclaimer
        │
        ├── "/job/:jobId" → JobStatusPage
        │   └── ProgressTracker
        │
        └── "/results/:jobId" → ResultsPage
            ├── TradeRecommendation
            ├── ValidationBadge
            ├── ChartGallery
            ├── EvidenceMap
            └── Disclaimer
```

### Data Flow Diagram

```
User Input                  API Layer                    Backend
    │                          │                           │
    │  Enter ticker,           │                           │
    │  click "Run Scout"       │                           │
    ├─────────────────────────▶│  POST /api/scout          │
    │                          ├──────────────────────────▶│
    │                          │  {job_id}                  │
    │                          │◀──────────────────────────┤
    │  Navigate to /job/{id}   │                           │
    ├─────────────────────────▶│                           │
    │                          │  GET /api/status/{id}     │
    │  Poll every 2s           │  (polling)                │
    │◀─────────────────────────│◀──────────────────────────│
    │  Show progress           │                           │
    │                          │                           │
    │  status=completed        │                           │
    │  Auto-navigate to        │                           │
    │  /results/{id}           │  GET /api/result/{id}     │
    ├─────────────────────────▶├──────────────────────────▶│
    │                          │  {full ScoutResult}       │
    │  Display results         │◀──────────────────────────│
    │◀─────────────────────────│                           │
```

---

## State Management Strategy

| State Type | Tool | Where |
|------------|------|-------|
| Server state (job status, results) | React Query (`@tanstack/react-query`) | Query cache |
| UI state (loading, error, form input) | `useState` | Component-local |
| Navigation context (jobId) | URL params via React Router (`useParams`) | URL |
| Polling | React Query's `refetchInterval` | JobStatusPage |

---

## Routing Table

| Path | Component | Description |
|------|-----------|-------------|
| `/` | `HomePage` | Ticker input form, job history list |
| `/job/:jobId` | `JobStatusPage` | Real-time pipeline progress tracking |
| `/results/:jobId` | `ResultsPage` | Full analysis results display |

---

## Quick Start

```bash
# 1. Install dependencies
cd frontend
npm install

# 2. Start development server
npm run dev
# Server runs at http://localhost:5173

# 3. Build for production
npm run build

# 4. Preview production build
npm run preview
```

---

## Build & Preview Commands

| Command | Description |
|---------|-------------|
| `npm run dev` | Start Vite dev server with HMR on port 5173 |
| `npm run build` | TypeScript compile + Vite production build to `dist/` |
| `npm run lint` | Run ESLint on all files |
| `npm run preview` | Serve production build locally |

---

## Proxy Configuration

The Vite dev server proxies `/api` requests to the backend:

```typescript
// vite.config.ts
server: {
    port: 5173,
    proxy: {
        '/api': {
            target: 'http://localhost:8000',
            changeOrigin: true,
        },
    },
}
```

This means:
- Frontend: `http://localhost:5173`
- API calls like `GET /api/health` → Proxied to `http://localhost:8000/api/health`
- No CORS issues during development

---

## Key Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `react` | ^19.2.0 | UI library |
| `react-dom` | ^19.2.0 | DOM renderer |
| `react-router-dom` | ^7.13.0 | Client-side routing |
| `@tanstack/react-query` | ^5.90.20 | Server state management & polling |
| `axios` | ^1.13.4 | HTTP client |
| `tailwindcss` | ^4.1.18 | Utility-first CSS |
| `@tailwindcss/vite` | ^4.1.18 | Tailwind CSS Vite plugin |
| `vite` | ^7.2.4 | Build tool & dev server |
| `typescript` | ~5.9.3 | Type checking |

---

## File Structure

```
frontend/
├── src/
│   ├── main.tsx                    # React entry point (StrictMode + App)
│   ├── App.tsx                     # Router + React Query setup
│   ├── index.css                   # Global styles, Tailwind import
│   ├── pages/
│   │   ├── HomePage.tsx            # Ticker input + job history
│   │   ├── JobStatusPage.tsx       # Pipeline progress tracking
│   │   └── ResultsPage.tsx         # Full analysis results
│   ├── components/
│   │   ├── TickerInput.tsx         # Ticker form with research toggle
│   │   ├── ProgressTracker.tsx     # Step indicators + live logs
│   │   ├── ChartGallery.tsx        # Chart images + vision analysis
│   │   ├── TradeRecommendation.tsx # Trade recommendation card
│   │   ├── ValidationBadge.tsx     # Validation review display
│   │   ├── EvidenceMap.tsx         # Evidence map visualization
│   │   └── Disclaimer.tsx          # Legal disclaimer
│   ├── services/
│   │   └── api.ts                  # Axios API client
│   └── types/
│       └── index.ts                # TypeScript interfaces
├── vite.config.ts                  # Vite configuration
├── tsconfig.json                   # TypeScript project references
├── tsconfig.app.json               # App TypeScript config
├── tsconfig.node.json              # Node TypeScript config
├── eslint.config.js                # ESLint flat config
├── package.json                    # Dependencies and scripts
└── index.html                      # HTML entry point
```
