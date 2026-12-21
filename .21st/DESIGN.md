# Project design context

## Product

Card fraud analyst dashboard built with React 19, Vite, and CSS.

## Direction

Use a light analyst workspace with a deep evergreen navigation rail, teal
actions, and restrained risk colors. Give alerts clear decision filters and
next actions while keeping transaction tables dense. Keep the customer-side
Demo bank visually distinct with a quiet marble surface.

## Tokens

- Canvas: `#f3f5f4`; surface: `#ffffff`; ink: `#18272b`.
- Muted text: `#74808a`; borders: `#e6eaed`; accent: `#087f75`.
- Navigation: `#172a2a`; active item: `#28423d`.
- Fraud: `#b5423c`; legitimate: `#18734f`.
- Use system UI text and tabular numerals for measurements and amounts.
- Use 4px spacing steps, 11px card corners, and 8px control corners.
- Keep shadows subtle and motion brief. Respect reduced-motion preferences.

## Patterns

- KPI summary row.
- Filterable transaction table.
- Vertical workspace navigation with an active marker.
- Alert queue with segmented decision filters and clear analyst actions.
- Token status tiles for simulated card profiles.
- Status labels pair color with text.
- Keep table and filters usable on narrow screens.

## References

- [Audit Log Table](https://21st.dev/@arihantcodes_1f7b8c4d/components/audit-log-table): compact filters and clear row hierarchy.
- [Insight Cards](https://21st.dev/@arihantcodes_1f7b8c4d/components/insight-cards): metric hierarchy; omit trend claims without API data.
- [Fraud Card](https://21st.dev/@amanshakya1808/components/fraud-card) was reviewed and dropped; it targets email security and does not fit the transaction monitor.

## Constraints

- Preserve the separation between source fraud labels and model predictions.
- Use API-backed values only; do not imply trends without measured data.
- Avoid invented metrics and unnecessary chart libraries. Restrict textured
  surfaces to the Demo bank experience.
