# Interface Design

This frontend guide draws on two references: **Airtable for the inventory panel**
and **Perplexity for the chat**. Both share navigation and basic controls, while
each uses a layout and density suited to its task.

## Shared Foundation

| Element | Guideline |
| --- | --- |
| Typography | `Inter, system-ui, sans-serif`. Use weight 400 for body text and 500 for controls and emphasis. Use size and spacing to establish hierarchy. |
| Surfaces | White `#ffffff` for forms and cards; thin `#d7dbdd` borders for controls and dividers. Prefer flat surfaces to shadows. |
| Actions | Use near-black `#181d26` with white text for primary buttons and white with an outline for secondary buttons. Use one primary action per step. Underline links in blue `#1b61c9`. |
| Geometry | Use 4, 8, 12, 16, 24, and 32 px spacing. Use a 6 px corner radius for fields and 12 px for cards and action buttons. Reserve pill shapes for badges and chat controls. |
| States | Use dark green for success or availability, amber for warnings or pending states, and dark red for errors. Always label statuses, even when they also use color or an icon. |
| Accessibility | Provide visible focus, primary touch targets of at least 44 × 44 px, and AA contrast for text and controls. Use labels rather than relying on placeholders. |

Keep global navigation in the same position and use the same components when
switching between Chat and Administration. Conversation history is local to the
chat. On narrow screens, keep navigation accessible without taking up the content
column. Use Brazilian Portuguese (`pt-BR`) for UI copy, numbers, and dates.

## Inventory Panel — Airtable

The Airtable analysis mainly describes its **marketing site**. Borrow the white
background, dark `#181d26` text, thin dividers, and filled and outlined button
pair. The inventory grid is an adaptation for this product: skip marketing bands,
decorative cards, and gradients.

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

Use Perplexity's reading layout: an off-white `#fbfbfb` background, deep teal
`#0b2833` text, an understated history sidebar, and a central column with more
breathing room than the inventory table. Keep the shared sans-serif font; the
reference uses serif type in editorial sections such as news and plans.

- **Conversation:** use a history sidebar up to 280 px wide on desktop that
  collapses below 768 px. Show the question above the answer, with 16 px answer
  text and 24 px line height. Separate turns with whitespace or subtle dividers.
- **Composer:** use a white background, a thin border, and a 20 px corner radius.
  Center it in the initial state at up to 640 px wide. After the first question,
  place it at the bottom of the conversation column for follow-up questions. Use
  the same dark fill for the send button as for primary buttons in the panel.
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
