---
date_created: 2026-10-20
date_modified: 2026-12-10
title: Design Language
description: Current OC HQ design system — DaisyUI themes, typography, spacing, components, icons, and accessibility rules
---

# OC HQ Design Language

This is the working design standard for OC HQ. It reflects the current SvelteKit
implementation and the direction for new UI work: clean, readable, internal-ops
software with semantic DaisyUI tokens and very little decoration.

## Core rules

1. **Clarity first.** Use meaningful labels and a simple hierarchy. Do not add
   decorative numbering, eyebrow/kicker labels, or marketing-style slugs to
   ordinary internal tools.
2. **Readable type.** Body text should normally be `text-sm` (14px) or larger.
   Do not use `text-xs` or smaller for meaningful content, table data, labels,
   or navigation.
3. **Semantic tokens.** Use DaisyUI/theme tokens (`bg-base-100`,
   `text-base-content`, `border-base-300`, `bg-primary/10`) rather than raw
   hex values or Tailwind gray palettes.
4. **One component culture.** Prefer shared components from
   `src/lib/components/ui/` when they exist. DaisyUI classes are acceptable in
   feature code where no shared wrapper exists or where a simple native/DaisyUI
   control is the right implementation. Do not introduce another component kit.
5. **Both themes.** Check light and dark appearances before shipping UI.
6. **Accessibility is part of design.** Visible labels, keyboard operation,
   focus indication, sufficient contrast, and accessible names are required.

## Implementation map

```text
frontend/src/app.css                 <- DaisyUI theme tokens and global base styles
frontend/src/lib/components/ui/      <- reusable shadcn-style component implementations
frontend/src/lib/components/         <- app-specific composed components
frontend/src/lib/components/icons/   <- local icon components, including Heroicons
frontend/src/routes/                 <- pages composed from shared and feature components
```

The older `design/` and `native/` component directories have been removed. Some
feature pages still use DaisyUI classes directly; new shared patterns should be
added to `ui/` or another clearly named shared component instead of copied
repeatedly.

## Themes

The themes are defined in `frontend/src/app.css`:

- `hq` — light theme, default
- `hq-dark` — dark theme

The initial theme follows the stored user preference, then the document theme,
then `prefers-color-scheme`. The top-bar theme toggle stores the user's choice
in `localStorage` under `ocmc-theme` and updates `data-theme` plus
`color-scheme`.

### Light theme tokens

| Token | Value | Main use |
| --- | --- | --- |
| `base-100` | `#ffffff` | cards, sidebar, menus, inputs |
| `base-200` | `#f8faff` | page background and subtle fills |
| `base-300` | `#e4e8f5` | borders and dividers |
| `base-content` | `#21232a` | primary text |
| `primary` | `#0078b4` | primary actions, links, focus, active states |
| `primary-content` | `#ffffff` | text on primary |
| `secondary` | `#6e7392` | secondary emphasis and inactive states |
| `accent` | `#ffd166` | highlights only |
| `success` | `#15803d` | success states |
| `warning` | `#d97706` | warning states |
| `error` | `#e71d32` | errors and destructive states |

### Dark theme tokens

| Token | Value |
| --- | --- |
| `base-100` | `#2e3140` |
| `base-200` | `#21232a` |
| `base-300` | `#3d404f` |
| `base-content` | `#e4e8f5` |
| `primary` | `#00b5ff` |
| `primary-content` | `#052a38` |
| `secondary` | `#9aa0c3` |
| `accent` | `#ffd166` |
| `success` | `#4ade80` |
| `warning` | `#fcd34d` |
| `error` | `#fb7185` |

Use opacity modifiers or `color-mix()` for tints. Do not invent additional
brand hex values.

## Typography

The app imports **Figtree Variable**. The CSS font stack currently names
`Inter` before `Figtree Variable`, but Inter is not bundled; in practice the
bundled fallback is Figtree unless the user already has Inter installed. Do not
add another font family. A future cleanup should either bundle Inter or remove
it from the stack.

| Use | Utility / style |
| --- | --- |
| Page title | `text-2xl font-bold tracking-tight` or equivalent one-per-page H1 |
| Section title | `text-lg` or `text-xl`, weight 600 |
| Card/subsection title | `text-base`, weight 600 |
| Default body and controls | `text-sm` (14px) |
| Larger explanatory text | `text-base` |
| Secondary text | `text-base-content/60` to `/70`, not a smaller font size |
| Numeric data | `tabular-nums` |

Rules:

- Use one H1 per page.
- Prefer clear nouns and verbs over eyebrow labels.
- Do not use uppercase micro-labels as a substitute for hierarchy.
- Use uppercase sparingly, only where it is already established for sidebar
  section titles or compact table headings, and keep the text readable.
- Do not use weight 800/900 or decorative font families.

## Spacing and sizing

- Stay on the Tailwind 4px spacing scale. Avoid arbitrary magic spacing unless
  a specialized layout genuinely requires it.
- Page content is generally `px-4 py-5 sm:px-6 sm:py-6` inside the shell.
- Use `gap-4` to `gap-6` between major sections; use smaller gaps inside compact
  rows.
- Desktop sidebar width is `w-64` (256px). The top bar is sticky, at least
  `min-h-16`, with `bg-base-100/90`, `backdrop-blur`, and a bottom border.
- Form controls and buttons should be comfortable to activate. Use `min-h-11`
  for important touch actions when the compact DaisyUI size would be too small.
- Tables may use `table-sm` for dense administrative data, but readability wins
  over density.

## Radius, borders, and elevation

Radius tokens come from DaisyUI:

- `--radius-selector: 0.375rem`
- `--radius-field: 0.5rem`
- `--radius-box: 0.625rem`

Use existing semantic radius utilities (`rounded-lg`, `rounded-xl`) unless a
component already defines its shape.

Borders use `border-base-300`; `app.css` maps those borders to a subtle themed
border color. Dividers should not be darker than the surrounding surface.

The current app still uses `shadow-sm` on many cards. New work should prefer
flat bordered surfaces and reserve stronger shadows for floating layers such as
dialogs, popovers, dropdowns, and toasts.

## Icons

OC HQ is migrating from Lucide to **Heroicons**.

- Prefer Heroicons for new or updated UI.
- Local Heroicon components live in `src/lib/components/icons/hero/` and use
  the solid Heroicons paths with `fill="currentColor"`.
- Lucide remains in many existing pages as legacy implementation; do not expand
  it into newly touched UI when a Heroicon equivalent exists.
- Do not use emoji as UI icons.
- Common sizes are `size-4` inside controls and navigation, `size-5` for
  standalone or section icons, and larger sizes only for empty states.
- Decorative icons get `aria-hidden="true"`; accessible names belong on the
  containing button/link or in visually hidden text.
- Icon-only buttons always need an accessible `aria-label`.
- Icons inherit color from text; tint with semantic `text-*` classes.

## Components

### Buttons and actions

- Prefer shared button components where available; otherwise use consistent
  DaisyUI button classes with semantic variants.
- Use one visually primary action per view or card. Secondary actions should be
  outline/ghost/soft.
- Destructive actions must be clearly labeled. If they are irreversible, use a
  confirmation pattern appropriate to the action.
- Do not place meaningful actions in icon-only controls unless the icon is
  universally clear and the control has an accessible name.

### Forms

- Use native form semantics: real labels, fieldsets where useful, correct input
  types, textarea for long text, and submit buttons.
- Shared field/input/dialog/select primitives exist under `ui/`; use them when
  they fit. Simple DaisyUI/native controls are acceptable when they provide
  better behavior or less complexity.
- Validation errors should be visible near the form and must not rely only on a
  toast hidden behind a modal.
- Keep labels visible. Placeholder text is not a label.

### Tables and data displays

- Use semantic tables with captions or accessible names.
- Numeric columns use `tabular-nums`; actions usually align to the end.
- Empty states should explain what is missing and offer at most one clear next
  action.
- Loading states should use skeletons shaped like the content where practical;
  avoid full-page spinners for partial loads.

### Dialogs, menus, and popovers

- Dialogs need visible titles and accessible labeling.
- Menus and popovers must be keyboard operable and must close predictably.
- Do not build z-index-heavy overlays when the native top layer/popover or an
  existing dialog primitive can do the job.
- Error messaging inside dialogs must remain visible while the dialog is open.

## Motion and interaction states

- Hover states usually shift the background to `base-200` or a soft semantic
  tint. Text contrast must remain readable.
- Focus uses the global `:focus-visible` outline from `app.css` — currently a
  1px primary-colored ring with a 2px offset. Do not remove it without a more
  visible replacement.
- Transitions should be subtle and short (`transition-colors`, roughly 150–200ms).
  Avoid springs, bounces, scale tricks, and long animation.
- Disabled controls use the real `disabled` attribute and built-in control
  styling rather than pointer-event or opacity hacks.

## Accessibility requirements

- Every interactive element needs an accessible name.
- Use semantic HTML before ARIA; add ARIA only when the native element cannot
  express the behavior.
- Keyboard users must be able to reach, operate, and escape menus, dialogs, and
  composite controls.
- Color cannot be the only indicator of status; pair it with text or an icon.
- Check contrast in both themes, especially soft badges, colored event bars,
  hover states, and disabled text.

## Practical do / don't

| Do | Don't |
| --- | --- |
| Use `bg-base-100`, `border-base-300`, `text-base-content` | Use raw hex or `text-gray-*` |
| Use `text-sm` or larger for meaningful text | Hide important metadata in tiny text |
| Use Heroicons in new/updated UI | Add new Lucide usage to migrated surfaces |
| Use semantic HTML forms and buttons | Make clickable `<div>` controls |
| Prefer flat bordered cards | Add decorative gradients, glows, or heavy shadows |
| Keep one primary action visually dominant | Fill toolbars with competing primary buttons |
| Test light and dark themes | Ship a light-only color mix |
| Verify keyboard and browser behavior | Rely only on visual inspection |
