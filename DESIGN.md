# Interface Design

This frontend guide draws on two references: **Airtable for the inventory panel**
and **Perplexity for the chat**. Both share navigation and basic controls, while
each uses a layout and density suited to its task.

## Shared Foundation

Use Inter with regular body text, medium control labels, and bold page headings.
The navy rail (#102446) and amber bolt identify ÉFácil Ferragista. Use cobalt
(#2356d8) for primary actions, active navigation, focus, and selected borders.
Use ink (#132749) for body text. Place white panels with 16 px corners and a
subtle shadow on a cool gray canvas (#f5f7fc). Use thin dividers within panels.

Keep the four destinations in order: “Estoque”, “Enriquecimento”, “Importar”,
and “Chat”. At 1024 px and above use a 224 px left rail. On smaller screens
use a compact top bar with visible labels. Mark the active link with
`aria-current` and keep “Demonstração” visible in the demo.

Use the local shadcn/ui-style Button and Badge components in
`frontend/src/shared/ui/`. Use one filled action per step and outlined
secondary actions. Keep touch targets at least 44 px high, provide visible
keyboard focus, and label every status. Pair green with availability or
confirmation, rose with unavailable stock or failure, amber with uncertainty,
and blue with pending work. Use Brazilian Portuguese for UI text and formats.

## Inventory Panel — Airtable

Keep the grid compact. Above the search field, show “Todos”, “Disponíveis”,
and “Indisponíveis” as selectable totals. Counts reflect the search query
before filtering by availability. Mark selection with a cobalt outline and
`aria-pressed`. On phones, put the code below the product name and quantity
below the price.

- **Enrichment:** show progress and labeled counts above search and status
  filters. Separate confirmed evidence from uncertain matches. Keep retry
  actions next to eligible items and confine horizontal scrolling to the grid.
- **Catalog:** use a compact table with 14 px text, subtle row dividers, and
  filters above it. Right-align prices and quantities with tabular numerals. On
  narrow screens, keep filters and actions visible and limit horizontal scrolling
  to the table.
- **Import:** organize the flow into selection, review, and completion. In the
  preview, show counts for new, updated, missing, zero-stock, and negative-stock
  items. The two stock counts can overlap with the new and updated counts, so
  do not add them up as a total of changed products.
- **Confirmation:** place a cream-colored warning next to the confirmation.
  Explain that items missing from the snapshot, or with zero or negative stock,
  will become unavailable when the snapshot is applied. Enable the primary action
  only after the user confirms that the file covers the entire inventory.

## Chat — Perplexity

Use Perplexity's reading layout: a pale blue to white background, dark ink
text, a white history sidebar, and a central column with more
breathing room than the inventory table. Keep the shared sans-serif font; the
reference uses serif type in editorial sections such as news and plans.

- **Conversation:** use a history sidebar up to 280 px wide on desktop that
  collapses below 768 px. Show the question above the answer, with 16 px answer
  text and 24 px line height. Separate turns with whitespace or subtle dividers.
- **Composer:** use a white background, a thin border, and a 20 px corner radius.
  Center it in the initial state at up to 660 px wide. After the first question,
  place it at the bottom of the conversation column for follow-up questions. Use
  the same cobalt fill for the send button as for primary buttons in the panel.
- **Recommendations:** use compact product cards in place of the admin grid.
  Show the name, price in BRL, and availability using the same labels as the
  catalog. Show the latest inventory snapshot date alongside stock information.
  When a technical source is available, place it near the claim it supports.
  Teal `#016a71` can highlight small source badges; it does not replace the
  stock status colors or the primary action color.
- **No results or insufficient information:** say so in the conversation or ask
  for the missing detail. Use clear text for errors and loading states rather
  than relying on color or animation alone.

## References

Independent analyses from the [Awesome DESIGN.md](https://github.com/VoltAgent/awesome-design-md/)
collection by VoltAgent / getdesign.md: [Airtable](https://getdesign.md/airtable/design-md)
and [Perplexity](https://getdesign.md/perplexity/design-md).
