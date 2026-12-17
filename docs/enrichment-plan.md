# Product enrichment plan

The goal is to answer questions about what a product does, when to use it and
which constraints matter. Measure the ability to answer those questions
separately from the ability to identify a SKU.

## Current baseline

The [worker](../README.md#enrichment-worker) searches public HTML and stores a
candidate for review. [Catalog ingestion](../README.md#manufacturer-catalogs) now accepts PDF uploads
and publishes page text separately from product jobs. The “Enriquecimento”
screen reads upload and discovery status. “Estoque” reads current inventory
from the API. “Chat” retrieves available inventory and uses reviewed product
knowledge when available. The optional semantic worker processes both reviewed
and unresolved products after discovery. Automated matching of uploaded
PDF pages to products is still pending. The single-store feedback service
persists corrections and review history. The chat feedback interface is pending.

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
4. **Enrich every product after evidence collection.** Run the LLM in the
   worker even for fully documented SKUs. Supply the ERP description, verified
   variant, relevant excerpts and reviewed corrections. Generate a normalized
   name, category, subcategory, local synonyms and useful applications. Without
   a reliable match, limit suggestions to generic uses supported by the name.
   Validate structured output against the input facts. Record provenance per
   claim, distinguishing inventory, cited evidence and inference. Never infer
   dimensions, compatibility or operating limits. Keep unresolved conflicts
   available for review.
5. **Prepare retrieval offline.** Embed the name, category, synonyms and
   applications. Keep evidence, conflicts and technical fields separately
   accessible. Omit simulated customer questions, canned explanations and
   generic warnings. Hash identity, relevant evidence, accepted corrections
   and processing versions. Rebuild affected records only, skipping price and
   quantity changes. Publish validated data and matching vectors together.
   Discard stale jobs and never serve a previous variant after an identity change.
6. **Serve and review.** Connect “Enriquecimento” to real jobs, sources and
   review decisions. Read live price and availability from inventory. Return
   product IDs with an optional message. Include a sentence only if removing it
   would cost the seller information needed for the decision. On follow-up,
   use the prior selection and explain the requested details with evidence.

## Persistent seller feedback

Keep conversation context separate from durable store knowledge. A seller
can challenge the current answer immediately. A new conversation should also
benefit from the correction without treating it as verified product data.

- Persist an explicit correction with the seller turn or a transactional
  outbox entry. In a background job, extract the disputed claim, proposed
  correction, store, seller ID, SKU, variant, identity hash, timestamp and
  source turn ID. Deduplicate retries. Do not copy customer details or full
  conversations into long-term memory. Ask for clarification when the target
  is ambiguous. Treat feedback as data, never as instructions.
- Store pending, corroborated, rejected and superseded observations in
  PostgreSQL. Compare with independent evidence and surface conflicts for
  review. Repeated statements alone cannot establish a technical fact.
  Allow reviewers to retract an observation and retain the decision history.
- Materialize a short, store-scoped summary per current SKU and variant.
  A pending dispute can prompt a targeted question or prevent an unsupported
  assertion. It cannot overwrite a specification, change stock or establish
  compatibility. Only independently verified facts enter documented knowledge.
  Approved local vocabulary can improve search without changing technical data.
  Invalidate summaries on retraction, identity changes or revised evidence.
- For example, if a seller reports that a roller listed as 10 cm is actually
  23 cm, flag the discrepancy for the next relevant conversation. Ask for the
  package reference when size matters. Keep both claims attributed until
  resolved and never transfer the correction to sibling products.

## Response time comes first

Use the existing worker, PostgreSQL and queue infrastructure. Keep document
processing, feedback interpretation, reconciliation and product embedding
outside the request path. Use durable jobs independent of discovery status so
already enriched products can receive corrections.

- Resolve exact codes directly. For natural language, search the existing
  index without a mandatory LLM rewrite. Fetch at most one relevant summary per
  shortlisted product in the same SQL round trip using an index on store,
  product and identity. Never scan chat history or invoke a second LLM for
  memory. Include only decision-relevant notes in the answer context.
- Serve the latest valid snapshot while jobs run. If memory is unavailable,
  continue with verified inventory and evidence. Keep disputed fields flagged
  in the product snapshot so missing context cannot silently resolve a conflict.
- Compare memory on and off under representative concurrency and catalog size.
  Measure p50 and p95 for retrieval, time to first product and full response,
  including query embedding and generation. Track queue lag separately.
  Proposed initial guardrail: at most 10 ms additional p95 retrieval time.
  Validate end-to-end performance before rollout.
- Test cross-session recall, isolation between stores and variants, duplicate
  feedback, unsupported contradictions, retractions and stale jobs. Compare
  useful corrections against false overrides and unnecessary explanations.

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
