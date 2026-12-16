# Repository instructions

- Write all Git commit messages in English.
- Keep Git history linear. Always use rebase to incorporate upstream changes and integrate branches by fast-forward only. Never create merge commits.
- Write repository documentation in English, including README files and `DESIGN.md`. Quote UI labels in their original language when referring to them in documentation.
- Use Brazilian Portuguese (`pt-BR`) for user-facing UI text and locale-sensitive formatting.
- Keep imports at the top of each module. Document any necessary exception at the import site.
- Follow PEP 257 for Python docstrings. Document public modules, classes, functions, and properties in English, focusing on contracts and behavior that type hints do not convey.
- As exception handling grows, split `backend/exception_handlers.py` into modules by responsibility (such as inventory, authentication, and database). Keep `register_exception_handlers(app)` as the single registration entry point in `backend/main.py`.
- Enable the pre-commit hook using `README.md`. Resolve all lint and format warnings and errors before committing.

## Counter chat and RAG

- Start with the seller's decision. Most questions describe a problem, a task, a material or a desired result without naming a product. Find suitable items in the store's available inventory, including when the customer asks whether the store carries anything for that purpose. For example, “O que usar para infiltração na parede?” may require a question about the source of the moisture.
- Treat explicit names, models and codes as a smaller use case. A named product can still be a compatibility question. Examples include “A broca X serve para furar o material Y?” and “O assento X serve no vaso da marca Y?”. Identify the exact variant and check the relevant application, model or dimensions. Ask for missing details when they affect the answer.
- Read [the enrichment plan](docs/enrichment-plan.md) and [the semantic worker documentation](README.md#background-semantic-enrichment) before designing retrieval. Account for existing E5 embeddings, applications, synonyms and provenance in `product_knowledge`. Use reviewed evidence for technical claims. Similarity, brand alone and inferred uses cannot establish compatibility. Distinguish unknown compatibility from documented incompatibility.
- Read current price and availability from inventory. Recommend only active items with positive stock. Keep technical suitability separate from availability.
- Discuss retrieval alternatives and benchmark design with the user before implementing a RAG approach. Give most benchmark cases to unnamed needs. Score available, suitable recommendations, compatibility evidence, clarifying questions and abstentions separately from exact SKU lookup. Include wrong variants and plausible but unsuitable products.
