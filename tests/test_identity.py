"""Check identity decisions independently of search and attribute extraction."""

import pytest

from backend.enrichment.identity import verify_identity
from backend.scraping.crawl import CrawlResult


def _page(title: str, body: str = "") -> CrawlResult:
    return CrawlResult("https://example.org/product", title, body)


@pytest.mark.parametrize(
    ("description", "title", "decision"),
    [
        ("Bomba AX-12 127V", "Bomba AX12 127 volts", "confirmed"),
        ("Bomba AX-12 127V", "Bomba AX12 220 V", "mismatch"),
        ("Bomba AX12 127V", "Bomba AX12", "uncertain"),
        ("Bomba AX12 127V", "Bomba AX12 127/220 V", "uncertain"),
        ("Bomba AX12", "Bomba AX12 220 V", "uncertain"),
        ("Bomba AX12", "Bomba AX120", "mismatch"),
        ("Bomba AX12", "Bomba AX12-B", "mismatch"),
        ("Rhodopas AM 712", "RHODOPAS AM-712", "confirmed"),
        ("Rhodopas AM 712", "RHODOPAS AM 713", "mismatch"),
        ("Broca aço 6mm", "Broca de Aço 0,6 cm", "confirmed"),
        ("Broca aço 6mm", "Broca de Aço 16 mm", "mismatch"),
        ('Conexão 1/2"', "Conexao 3/4 pol", "mismatch"),
        ("Tinta 3,6L", "Tinta 3600 ml", "confirmed"),
        ("Tinta 3,6L", "Tinta 18 L", "mismatch"),
        ("Tinta azul", "Tinta azul", "uncertain"),
        ("", "Bomba AX12", "uncertain"),
    ],
)
def test_variant_identity(description, title, decision):
    assert verify_identity(description, None, _page(title)) == decision


@pytest.mark.parametrize(
    "body",
    [
        "## Bomba AX12 220V\n## Bomba AX12 127V",
        "- Bomba AX12 220V\n- Bomba AX13 220V",
        "# Bomba AX12 220V\nProdutos relacionados: outra bomba",
        "GTIN: 4006381333931\nEAN: 7894900011517",
        "# Bomba AX12 220V\nTensão: 127 V",
        "# Bomba AX12 220V\nMedidas: 12mm ou 14mm",
    ],
)
def test_unscoped_page_with_multiple_variants_is_never_promoted(body):
    page = _page("Bomba AX12 220V", body)
    assert verify_identity("Bomba AX12 220V", None, page) == "uncertain"


def test_technical_sections_belong_to_the_same_product():
    page = _page(
        "Loja",
        "# Furadeira 220 V\n## Especificações\nTensão: 220 V\n### **Aplicações:**",
    )
    assert verify_identity("Furadeira 220 V", None, page) == "confirmed"


@pytest.mark.parametrize(
    "section",
    ["## Especificações técnicas\nTensão: 127 V", "## Ficha técnica: outra furadeira"],
)
def test_section_labels_cannot_hide_a_second_variant(section):
    page = _page("Furadeira 220 V", f"# Furadeira 220 V\n{section}")
    assert verify_identity("Furadeira 220 V", None, page) == "uncertain"


def test_never_assembles_model_and_voltage_from_different_listings():
    page = _page("Catálogo", "- Bomba AX12\n- Outra bomba 220 V")
    assert verify_identity("Bomba AX12 220V", None, page) == "uncertain"


@pytest.mark.parametrize(
    "body",
    [
        "- Bomba Azul 220V\n- Bomba Verde 220V",
        "| Bomba Azul | 220 V |\n| Bomba Verde | 220 V |",
        "[Bomba Azul 220V](https://example.org/a)\n[Bomba Verde 220V](https://example.org/b)",
    ],
)
def test_equal_voltage_does_not_make_two_listings_one_product(body):
    page = _page("Bomba Azul 220V", body)
    assert verify_identity("Bomba Azul 220V", None, page) == "uncertain"


def test_matching_gtin_cannot_override_variant_conflict():
    page = _page("Bomba AX12 127V", "EAN: 4006381333931")
    assert verify_identity("Bomba AX12 220V", "4006381333931", page) == "mismatch"


def test_only_valid_labeled_gtins_are_decisive():
    page = _page("Ficha técnica", "**EAN-13:** 4006381333931")
    assert verify_identity("Bomba", "04006381333931", page) == "confirmed"
    assert verify_identity("Bomba", "7894900011517", page) == "mismatch"
    assert verify_identity("Bomba", "4006381333930", page) == "uncertain"
    unlabeled = _page("Ficha técnica", "Pedido: 4006381333931")
    assert verify_identity("Bomba", "4006381333931", unlabeled) == "uncertain"


def test_storefront_noise_does_not_supply_models():
    page = _page(
        "Chave ajustável 10 pol Vonder",
        """
### Adicionar ao seu pedido
# Chave ajustável 10" Vonder
[Visite a loja](https://example.org/AX12?ref=AB123)
4,7 de 5 estrelas
Em até 12x
Cupom R$20 : PROMO20
### Política de devolução
""",
    )
    assert verify_identity('Chave ajustável 10" [Vonder]', None, page) == "confirmed"


@pytest.mark.parametrize(
    "conflict", ["[127 V](https://example.org)", "Modelo: AX13", "Escolha a voltagem"]
)
def test_visible_conflicts_survive_storefront_cleanup(conflict):
    page = _page(
        "Bomba AX12 220V",
        f"# Bomba AX12 220V\n{conflict}\n## Produtos relacionados\nAX14",
    )
    assert verify_identity("Bomba AX12 220V", None, page) == "uncertain"


def test_labeled_gtin_distinguishes_otherwise_similar_products():
    page = _page("Produto", "EAN: 4006381333931")
    assert verify_identity("Produto", "4006381333931", page) == "confirmed"
    assert verify_identity("Produto", "7894900011517", page) == "mismatch"
    reference = _page("Produto", "Ref: 4006381333931-9926")
    assert verify_identity("Produto", "4006381333931", reference) == "uncertain"


def test_related_section_is_scoped_only_after_a_product_heading():
    title = "Bomba AX12 220 V"
    related = "## Produtos relacionados\n# Bomba AX13 127 V"
    assert verify_identity(title, None, _page(title, related)) == "uncertain"
    assert (
        verify_identity(title, None, _page(title, f"# {title}\n{related}"))
        == "confirmed"
    )
