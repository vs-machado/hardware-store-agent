"""Read a bounded subset of Schema.org products without resolving external contexts."""

import json
from dataclasses import dataclass

from backend.gtin import canonical_gtin


@dataclass(frozen=True)
class StructuredProduct:
    """Keep a product's own identity and scalar fields isolated from sibling nodes."""

    name: str
    gtin: str
    brand: str = ""
    model: str = ""
    material: str = ""
    color: str = ""


def _text(value: object) -> str:
    if not isinstance(value, str) or len(value) > 240 or not value.isprintable():
        return ""
    return value.strip()


def _product(node: dict) -> StructuredProduct | None:
    name = _text(node.get("name"))
    codes = set()
    for key in ("gtin", "gtin8", "gtin12", "gtin13", "gtin14"):
        if key not in node:
            continue
        value = node[key]
        value = str(value) if isinstance(value, int) else _text(value)
        if not canonical_gtin(value) or (key != "gtin" and key != f"gtin{len(value)}"):
            return None
        codes.add(value)
    if not name or len({canonical_gtin(code) for code in codes}) != 1:
        return None
    brand = node.get("brand")
    if isinstance(brand, dict):
        brand = brand.get("name")
    return StructuredProduct(
        name,
        min(codes, key=len),
        _text(brand),
        _text(node.get("model")),
        _text(node.get("material")),
        _text(node.get("color")),
    )


def read_products(scripts: list[str]) -> tuple[StructuredProduct, ...]:
    """Read product roots, graphs and explicit variants, ignoring offers and lists of recommendations."""
    products = {}
    for script in scripts[:32]:
        if len(script) > 256000:
            continue
        try:
            pending = [json.loads(script)]
        except (ValueError, RecursionError):
            continue
        while pending:
            node = pending.pop()
            if isinstance(node, list):
                pending.extend(node)
                continue
            if not isinstance(node, dict):
                continue
            types = node.get("@type", [])
            if isinstance(types, str):
                types = [types]
            if not isinstance(types, list):
                continue
            if "Product" in types and (product := _product(node)):
                products[product] = None
            if "ProductGroup" in types:
                pending.append(node.get("hasVariant"))
            pending.append(node.get("@graph"))
    return tuple(products)
