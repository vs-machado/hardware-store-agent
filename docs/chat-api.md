# Counter chat API

`POST /api/chat` accepts JSON and uses HTTP Basic authentication for active
seller and administrator accounts. The frontend keeps credentials in memory
for the page session.

```json
{
  "question": "Vocês têm trena de 5 m?",
  "history": []
}
```

`question` has 1–2,000 characters after trimming. `history` contains up to ten
successful turns from the same conversation, oldest first. Each entry contains
the previous `question` and `answer` strings, with a 4,000-character limit for
each history answer. The backend treats these fields
as untrusted context and checks product facts against the current inventory.

```json
{
  "action": "show",
  "answer": "Encontrei uma trena de 5 m.",
  "products": [
    {
      "code": "001058",
      "name": "Trena 5 m × 19 mm",
      "price": "29.90",
      "quantity": "17",
      "unit": "un."
    }
  ],
  "snapshot_date": "2026-12-08"
}
```

The action is `show`, `clarify`, or `no_match`. The answer is plain text in
Brazilian Portuguese. A `show` response includes one to five available
products. The other actions have an empty product list. Codes are strings and
preserve leading zeros. Prices are decimal strings in BRL. Quantities are
positive decimal strings and `unit` can be null. `snapshot_date` gives the
date of the latest applied inventory import in São Paulo as YYYY-MM-DD, or
null when no such import is recorded.

A 401 requests credentials, a 403 indicates insufficient access, a 422
indicates invalid input, and a 503 indicates temporary service unavailability.
