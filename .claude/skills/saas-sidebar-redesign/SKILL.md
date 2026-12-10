---
name: saas-sidebar-redesign
description: Redesign a Vue 3 app's UI into a modern SaaS-style interface with a vertical navigation sidebar on the left instead of a top nav bar, consistent spacing, and a polished professional look. Use this skill whenever the user asks to modernize, restyle, polish or "make it look like a SaaS app", move navigation to a sidebar or left rail, replace a top navbar, add design tokens or a spacing scale, or generally make a Vue dashboard look more professional, even if they never say "sidebar" or "skill".
---

# SaaS sidebar redesign for Vue 3

Turn a Vue 3 app with a top navigation bar into a SaaS-style layout: fixed left sidebar, a clean content area, and one consistent set of design tokens. The goal is a visual change only. The app should behave exactly as before, because users judge a redesign by whether anything broke.

## Default scope: restyle, keep behavior

Change layout and styling. Do not change routes, API calls, data logic, store/composable behavior or existing i18n keys. The only content change allowed is adding a nav label or icon where the sidebar needs one. If a view needs markup changes to fit the new look, keep them minimal and say so in the summary. Ask the user before doing a deeper per-view restructure.

## Project rules to respect first

Read the project's CLAUDE.md before editing. In this repo family the rules usually include: delegate significant `.vue` edits to the project's Vue subagent if one exists, no emojis in the UI, unique `v-for` keys, and keep the existing palette family. A project rule beats this skill's defaults.

## Workflow

1. **Inspect.** Find the shell component (usually `App.vue`): the top nav markup, the router links, the global CSS, and any filter bar or header that sits under the nav. List every route and its label key. Note which global classes views already share (`.card`, `.badge`, `.stat-card`, `.page-header`, tables) because restyling those once restyles every view.
2. **Define tokens.** Put design tokens in one `:root` block in the global stylesheet (see `Tokens` below). Reuse the existing palette values where they exist and map them to token names, so views that already use those colors keep working.
3. **Build the shell.** Replace the top nav with a two-column layout: sidebar plus main area (see `Layout`).
4. **Restyle shared classes.** Update the global card, badge, table, button and form-control styles to use tokens. Do this before touching any single view.
5. **Fix stragglers.** Search views for hardcoded colors, ad-hoc paddings and fixed widths that fight the new layout. Replace them with tokens only where they look wrong. Do not rewrite views that already look right.
6. **Verify.** Run the production build. If the app can be run, load every route at desktop and narrow widths and look for overflow, a sidebar that covers content, and routes with a missing active state. Say plainly what you could not check.

## Layout

- Shell: CSS Grid, `grid-template-columns: var(--sidebar-w) 1fr`, full viewport height. The sidebar is `position: sticky; top: 0; height: 100vh` and scrolls on its own if the nav is long. The main area scrolls, not the page body behind the sidebar.
- Sidebar width 240px, with a collapsed 64px mode only if the user asks. Order top to bottom: brand block, nav list, then a bottom group for secondary controls such as the language switcher and profile menu. Moving those controls out of the old header keeps the content area clean.
- Nav items: a 40px-high row, 8px radius, 12px horizontal padding, medium weight text. States: default muted, hover with a subtle background, active with a tinted background plus accent-colored text and a 3px accent bar on the left edge. Keep the existing `router-link` and its `:class` active logic so routing is untouched; `router-link-exact-active` is fine for `/`.
- Group nav items under small uppercase section labels only if the app has more than about six routes. Never add icons as emoji. Use inline SVG with `stroke="currentColor"` so they follow the text color, and keep one icon style (1.5px stroke, 20px box).
- Content area: a top strip for the page filters (reuse the existing filter bar, restyled as a flat white bar with a bottom border), then the page with `padding: var(--space-6)` and `max-width` of roughly 1400px, centered.
- Narrow screens: below 900px the sidebar becomes an off-canvas drawer toggled by a menu button in a slim top bar. Without this the sidebar eats the screen on tablets and phones.

## Tokens

Default look is light with slate neutrals and a single accent. Use these unless the project already defines a palette, in which case map to it.

```css
:root {
  /* color */
  --bg: #f8fafc;            /* app background */
  --surface: #ffffff;       /* cards, sidebar, bars */
  --border: #e2e8f0;
  --text: #0f172a;
  --text-muted: #64748b;
  --accent: #2563eb;
  --accent-soft: #eff6ff;
  --success: #16a34a; --warning: #d97706; --danger: #dc2626; --info: #2563eb;
  /* spacing: 4px base, use only these */
  --space-1: 4px; --space-2: 8px; --space-3: 12px; --space-4: 16px;
  --space-5: 24px; --space-6: 32px; --space-8: 48px;
  /* shape and depth */
  --radius-sm: 6px; --radius: 8px; --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgb(15 23 42 / 0.05);
  --shadow: 0 1px 3px rgb(15 23 42 / 0.08), 0 1px 2px rgb(15 23 42 / 0.04);
  /* type */
  --font: Inter, system-ui, -apple-system, "Segoe UI", sans-serif;
  --sidebar-w: 240px;
}
```

Why these constraints matter: "consistent spacing" is the thing people notice most. Allowing only the spacing scale above, and borders over heavy shadows, is what makes a page look designed rather than assembled. The accent is used for the active nav item, primary buttons, links and focus rings, and nowhere else. Status colors are reserved for status.

If the user asks for a dark sidebar, only the sidebar surface and its text and hover tokens change (`#0f172a` surface, `#cbd5e1` text); the content area stays light.

## Shared component polish

- Cards: `--surface`, 1px `--border`, `--radius-lg`, `--shadow-sm`, `--space-5` padding, no colored left borders.
- Page header: title 24px semibold, optional muted one-line description, actions right-aligned, `--space-5` below.
- Tables: header row on `--bg`, 12px uppercase muted labels, 48px rows, 1px row dividers, no zebra, numeric columns right-aligned with tabular numerals (`font-variant-numeric: tabular-nums`). Wrap wide tables in a horizontally scrollable container.
- Badges: 12px text, pill radius, soft tinted background with the matching dark text.
- Buttons and inputs: 36px high, `--radius`, a visible 2px focus ring using the accent at low opacity. One primary style, one secondary (outlined) style.
- Typography: one font family, 14px body, 1.5 line height, weights 400/500/600 only.

## Verification and reporting

A visual change is easy to claim and hard to trust, so report what was actually checked: the build result, which routes were loaded and at which widths, and anything left unverified (for example when no browser tool is available). List the files changed and confirm that routes, API calls and i18n keys are untouched. Do not leave dev servers running that you started, and stop them by process id.
