# Product enrichment plan

The goal is to answer questions about what a product does, when to use it and
which constraints matter. Measure the ability to answer those questions
separately from the ability to identify a SKU.

## Current baseline

The [worker](../README.md#enrichment-worker) searches public HTML and stores a
candidate for review. [Catalog ingestion](../README.md#manufacturer-catalogs) now accepts PDF uploads
and publishes page text separately from product jobs. The “Enriquecimento”
screen shows real upload status alongside simulated product analysis. The next
step is matching inventory rows to extracted pages.

## Implementation order

1. **Import manufacturer documents on demand (implemented).** Start with text-based catalogs
   and technical sheets for Atlas, Vonder and Pevilon. Check reuse terms, then
   record the brand, source URL, edition, file hash and page numbers. Reuse
   unchanged documents across inventory imports. Flag image-only pages for
   review. Defer OCR until its benefit is measured.
2. **Link stock rows to catalog entries.** Start with exact GTINs. Match
   manufacturer references within a brand, retaining the original value and
   leading zeros. Vonder references may use spaces or dots. A Pevilon model
   can cover several finishes. Treat a name match as a candidate and check
   dimensions, voltage, packaging and other variant details even when the
   barcode matches. Route contradictions to review.
3. **Fill evidence gaps in order.** For unresolved identity or unavailable
   application details, query selected VTEX suppliers by valid GTIN. Check the
   exact returned SKU and use any manufacturer reference to retry the catalog.
   Then look for product pages on official brand domains. Keep Mercado Livre
   excluded. Stop once the necessary evidence is available. Measure each
   supplier's additional coverage before expanding the list.
4. **Use the LLM last.** For remaining gaps, suggest generic uses and search
   synonyms. Label each inference separately. Leave specific compatibility,
   safety limits, dosage and installation instructions unknown without
   applicable evidence. Preserve source excerpts for documented claims.
5. **Review and serve knowledge.** Connect the existing dashboard to real jobs.
   Show the matched variant, evidence, conflicts and inferred suggestions.
   Publish reviewed facts to chat and recheck affected links when identity or
   source editions change. Read prices and availability from inventory.

Use the existing worker, job queue and PostgreSQL. Keep document processing
out of the request path. Start with a single importer and a shared VTEX client.
The pilot did not establish a need for another service or database.

## Pilot baseline and acceptance checks

The pilot used 254 active rows selected by the first bracketed brand. It
combined scripted matching, targeted site searches and assisted review. It
did not measure unattended accuracy. Counts below use the first accepted
source for each link and each use, independently.

| Brand | Rows | Preliminary links | Uses with sources | Inferred only | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: |
| Atlas | 58 | 47 | 45 | 8 | 5 |
| Vonder | 112 | 96 | 92 | 17 | 3 |
| Pevilon | 84 | 55 | 11 | 60 | 13 |
| Total | 254 | 198 | 148 | 85 | 21 |

| First contributing source | Additional links | Additional documented uses |
| --- | ---: | ---: |
| Local catalogs | 186 | 125 |
| VTEX | 2 | 1 |
| Official sites | 10 | 22 |

Links include product families. A documented use may be basic and may already
be apparent from the name. The 148 documented uses (58.3%) include assisted
interpretation. Adding 85 unverified suggestions gives 233 potential uses
(91.7%). Neither percentage estimates recommendation accuracy or storewide
coverage. The VTEX comparison queried 240 GTINs per distributor, including
already linked products to measure overlap. Telhanorte returned 25 codes and
Dimensional returned none.

Before rollout, replay the same rows and a separate sample. Score exact SKU
matches, family matches, wrong variants, useful applications beyond the stock
name, unsupported claims and abstentions separately. Test customer questions
using the [chat evaluation guide](chat-evaluation.md). Include the Atlas roller
listed as 10 cm in inventory and 23 cm externally, and Pevilon taps sharing a
model across colors. Neither case should silently transfer variant details.
