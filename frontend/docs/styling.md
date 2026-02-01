# Styling Reference

> **File:** `src/index.css`
> **Purpose:** Global styles, Tailwind CSS v4 import, custom scrollbar styling, and dark theme foundation.

---

## Tailwind CSS v4

Imported via the new CSS-based import syntax:

```css
@import "tailwindcss";
```

Tailwind v4 uses a Vite plugin (`@tailwindcss/vite`) instead of the PostCSS plugin, configured in `vite.config.ts`.

---

## Global Body Styles

```css
body {
    margin: 0;
    padding: 0;
    background-color: #0f1117;
    color: #e4e6eb;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}
```

| Property | Value | Purpose |
|----------|-------|---------|
| Background | `#0f1117` | Deep dark blue-black base |
| Text color | `#e4e6eb` | Light gray/white for readability |
| Font | Inter (primary), system fonts (fallback) | Modern, clean sans-serif |

---

## Box Sizing Reset

```css
* {
    box-sizing: border-box;
}
```

Universal border-box ensures padding/borders don't affect element dimensions.

---

## Custom Scrollbar Styles

WebKit-based scrollbar customization for a consistent dark theme look:

```css
::-webkit-scrollbar {
    width: 8px;
}

::-webkit-scrollbar-track {
    background: #1a1d29;
}

::-webkit-scrollbar-thumb {
    background: #2d3148;
    border-radius: 4px;
}
```

| Part | Color | Description |
|------|-------|-------------|
| Track | `#1a1d29` | Dark background for the scrollbar track |
| Thumb | `#2d3148` | Slightly lighter thumb for visibility |
| Width | `8px` | Narrow scrollbar for minimal UI intrusion |
| Border radius | `4px` | Rounded thumb for modern look |

---

## Color Palette

All colors are applied via Tailwind arbitrary values (`[#hex]`) throughout the components.

### Background Colors

| Hex | Tailwind Usage | Purpose |
|-----|----------------|---------|
| `#0f1117` | `bg-[#0f1117]` | Page background, deepest layer |
| `#1a1d29` | `bg-[#1a1d29]` | Card backgrounds, secondary containers |
| `#1e2130` | `bg-[#1e2130]` | Component backgrounds (charts, recommendations) |
| `#2d3148` | `bg-[#2d3148]` | Borders, disabled states, progress bar track |
| `#3d4168` | `bg-[#3d4168]` | Hover state for download button |

### Text Colors

| Hex | Tailwind Usage | Purpose |
|-----|----------------|---------|
| `#e4e6eb` | (body default) | Primary text |
| `#8b8fa3` | `text-[#8b8fa3]` | Secondary/muted text, labels, descriptions |
| `#ffffff` | `text-white` | Emphasized text, buttons |

### Accent Colors

| Hex | Tailwind Usage | Purpose |
|-----|----------------|---------|
| `#2979ff` | `text-[#2979ff]`, `bg-[#2979ff]` | Primary blue — links, buttons, active states, evidence points |
| `#1565c0` | `bg-[#1565c0]` | Button hover state (darker blue) |
| `#00c853` | `text-[#00c853]`, `bg-[#00c853]` | Green — bullish, completed, approved, support levels |
| `#ff1744` | `text-[#ff1744]`, `bg-[#ff1744]` | Red — bearish, failed, errors, resistance levels, stop loss |
| `#ffd600` | `text-[#ffd600]`, `bg-[#ffd600]` | Yellow — sideways, warnings, disclaimers, REVISE status |
| `#9C27B0` | (chart only) | Purple — RSI line in generated charts |

### Opacity Variants

| Pattern | Usage |
|---------|-------|
| `bg-[#2979ff]/10` | 10% blue — tag backgrounds |
| `bg-[#2979ff]/20` | 20% blue — pattern chips |
| `bg-[#00c853]/20` | 20% green — APPROVED badge |
| `bg-[#ff1744]/10` | 10% red — risk notes background, error messages |
| `bg-[#ff1744]/30` | 30% red — risk notes border |
| `bg-[#ffd600]/10` | 10% yellow — disclaimer background |
| `bg-[#ffd600]/20` | 20% yellow — REVISE badge |
| `bg-[#ffd600]/30` | 30% yellow — disclaimer border |
| `bg-black/70` | 70% black — chart timeframe label overlay |

---

## Dark Theme Pattern

The app uses a fully dark theme with no light mode toggle. The color hierarchy creates depth:

```
Layer 0 (page):     #0f1117  ─── deepest
Layer 1 (cards):    #1a1d29  ─── slightly lighter
Layer 2 (items):    #1e2130  ─── component surfaces
Layer 3 (insets):   #0f1117  ─── nested dark areas (log feeds, indicator grid)
Border/divider:     #2d3148  ─── subtle borders
```

---

## Responsive Breakpoints

The app uses Tailwind's default responsive prefixes:

| Breakpoint | Usage |
|------------|-------|
| Default (mobile) | Single column layouts |
| `md:` (768px+) | `grid-cols-2` for chart gallery, validation checks, trade details |

Key responsive patterns:
- `max-w-4xl mx-auto` — HomePage (centered, max 896px)
- `max-w-3xl mx-auto` — JobStatusPage (centered, max 768px)
- `max-w-6xl mx-auto` — ResultsPage (wider for chart gallery, max 1152px)
- `grid grid-cols-1 md:grid-cols-2` — Charts, trade details, validation checks

---

## Animation Classes

| Class | Usage |
|-------|-------|
| `animate-spin` | Loading spinner on TickerInput button, ResultsPage loading |
| `animate-pulse` | Current step indicator on ProgressTracker |
| `transition-all duration-500` | Progress bar width animation |
| `transition-colors` | Button hover states, border focus states |
