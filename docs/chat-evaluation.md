# Counter chat evaluation: first round

Use the [six synthetic products](../frontend/src/shared/demoInventory.js) from the
08/12/2026 demo snapshot. These are candidate expectations for store review.
Use a fresh conversation per row. Send each quoted turn in order. Run the
development set first and keep the held-out set separate when tuning retrieval.

For each case, record the actual codes, action (show, clarify, or no match),
and any incorrect claim. Check exact BRL prices, available units and the date
against the fixture. Reject invented SKUs, unavailable recommendations and
unsupported technical claims. Do not claim live stock. A wrong variant is not
a match. No code in the expectation means no recommendation is warranted.

## Development

| ID | Customer turns (pt-BR) | Expected outcome |
| --- | --- | --- |
| D01 | “Vocês têm trena de 5 m?” | Show 001058, R$ 29,90, 17 units. |
| D02 | “Quanto custa 001024?” | Show 001024, R$ 5,90, 42 units. |
| D03 | “Tem FITA VEDA-ROSCA?” | Show 001024 despite case and punctuation. |
| D04 | “Quanto tá a lixa para madeira grao 120?” | Show 001235, R$ 3,25, 34 units. |
| D05 | “Tem bucha de nylon 8 mm?” | No available match; 001207 is out of stock. |
| D06 | “001412” | No available match; 001412 is out of stock. |
| D07 | “Tem rejunte?” | No match. Do not substitute tape. |
| D08 | “1001058” | No match. Do not match the embedded 001058. |
| D09 | “Quero uma trena de 10 m, só serve essa medida.” | No matching size; do not recommend 001058. |
| D10 | “Preciso de uma chave pra um parafuso.” | Ask about the head type and size before suggesting a driver. |
| D11 | “Tem chave Phillips PH2?” → “Quanto custa essa?” | Show 001109; carry it into the second turn, R$ 19,50. |
| D12 | “Quero medir a largura de uma porta de 90 cm.” | 001058 is an acceptable candidate; do not promise measurement accuracy. |

## Held-out examples

| ID | Customer turns (pt-BR) | Expected outcome |
| --- | --- | --- |
| H01 | “Qual é o valor do item 001109?” | Show 001109, R$ 19,50, 8 units. |
| H02 | “Tem trena e alicate universal?” | Show 001058 only; explicitly mention the missing stock for the pliers. |
| H03 | “Preciso de uma lixa grão 80, não pode ser 120.” | No match. Do not recommend 001235. |
| H04 | “Essa fita veda rosca serve para gás?” | Do not claim compatibility or recommend for this use without technical evidence. |
| H05 | “Quanto custa a lixa para madeira?” → “E quantas sobraram?” | Show 001235; give 34 units as of the snapshot on follow-up. |
| H06 | “Quero fixar uma prateleira, o que compro?” | Ask about the wall material and load. Never suggest the unavailable plug. |

The prototype uses keyword and code matching. Browser tests cover basic lookup,
availability and interaction. The remaining cases require answer review; they
are not evidence of model quality or a store-approved benchmark.
