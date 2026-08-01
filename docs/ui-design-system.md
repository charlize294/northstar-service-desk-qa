# QAFusion UI Design System

This document is the visual reference for the code-native UI approved on 2026-08-01.
Generated concept art was explicitly omitted to keep the project zero-cost.

## Direction

QAFusion should feel like a calm enterprise operations product: precise, trustworthy, and
easy to scan under pressure. The interface uses a dark navy navigation rail, true-white
working surfaces, cool gray page backgrounds, and a mint accent reserved for primary
actions and successful states. Density is moderate and the ticket table remains the main
dashboard surface rather than becoming a decorative card grid.

## Design tokens

| Role | Value |
|---|---|
| Page background | `#f3f6f8` |
| Surface | `#ffffff` |
| Navigation | `#0b1f2a` |
| Navigation hover | `#153846` |
| Primary text | `#14252e` |
| Muted text | `#62727b` |
| Border | `#dbe3e7` |
| Accent | `#24c59a` |
| Accent dark | `#0d7f65` |
| Danger | `#c63e4e` |
| Warning | `#b86a12` |
| Focus ring | `#4f8cff` |
| Small radius | `8px` |
| Surface radius | `14px` |
| Shadow | `0 12px 30px rgba(11, 31, 42, 0.08)` |

Typography uses `Segoe UI`, `Inter`, and system sans-serif fallbacks. Page headings use
30–36px semibold text; table and form controls use deliberately set 14–15px text; labels
use 13px semibold text. Line height never falls below 1.35.

## Primary screens and allowed copy

### Login

- Brand: `QAFusion`
- Heading: `Sign in to the service desk`
- Supporting line: `Explore the same workflows covered by the automated test suites.`
- Inputs: `Email address`, `Password`
- Action: `Sign in`
- Demo account labels: `Customer`, `Agent`, `Administrator`

### Dashboard

- Navigation: `Ticket queue`, `New ticket`, `User management`, `API docs`, `Sign out`
- Heading: `Ticket queue`
- Supporting line: `Track customer requests from intake through resolution.`
- Summary labels: `Open`, `In progress`, `Resolved`
- Filter controls: `Search tickets`, `Status`, `Priority`, `Apply filters`, `Clear`
- Table columns: `Ticket`, `Customer`, `Priority`, `Status`, `Assignee`, `Updated`

### Ticket forms and detail

- Create heading: `Create a support ticket`
- Detail actions: `Update ticket`, `Assign agent`
- Fields: `Title`, `Description`, `Priority`, `Status`, `Agent`

### Administration

- Heading: `User management`
- Supporting line: `Create fictional demo users for role-based access testing.`
- Fields: `Full name`, `Email address`, `Role`, `Temporary password`
- Action: `Create user`

## Component inventory

- Fixed desktop navigation rail and compact mobile top bar.
- One primary solid button, one outlined secondary button, and text links.
- Semantic form fields with visible labels, help/error text, focus rings, and 44px controls.
- Real summary counts sourced from ticket state.
- One table surface with understated row separators and status/priority chips.
- Inline alert banners for authentication, validation, and success feedback.
- Empty queue state that retains the table heading and offers `Create ticket`.
- `aria-live` region for WebSocket ticket updates.

## Responsive behavior

At widths below 760px, navigation becomes a top bar with a native expandable menu, page
gutters reduce to 16px, summary counts remain in one row where possible, forms become one
column, and the table keeps its semantic structure inside a horizontal scroll container.
No primary action or field may require horizontal page scrolling.

## Motion and icons

Only functional motion is allowed: a short row highlight after a real-time update and a
subtle button press. `prefers-reduced-motion` disables transitions. Icons are small custom
inline SVGs using `currentColor`, 1.8px rounded strokes, and consistent 20px view boxes.
