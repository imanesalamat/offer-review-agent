from pathlib import Path

from offer_agent.extract import extract_demo
from offer_agent.models import Offer, OfferLine
from offer_agent.review import load_catalog, load_history, potential_savings, review

ROOT = Path(__file__).resolve().parent.parent
CATALOG = load_catalog(ROOT / "data" / "catalog.csv")
HISTORY = load_history(ROOT / "data" / "price_history.csv")


def _review_one(desc, unit, qty, price, total=None):
    line = OfferLine(description=desc, unit=unit, quantity=qty, unit_price=price,
                     line_total=round(qty * price, 2) if total is None else total)
    return review(Offer(supplier="Test", lines=[line]), CATALOG, HISTORY)[0]


def test_sample_offer_end_to_end():
    offer = extract_demo(ROOT / "samples" / "oferta_maderas_norte.pdf")
    assert len(offer.lines) == 7
    results = review(offer, CATALOG, HISTORY)
    flagged = {r.line.description for r in results if r.needs_review}
    assert flagged == {
        "Panel contralaminado CLT 100mm calidad C24",   # 13% above other sites
        "Lamina impermeable transpirable",              # arithmetic error
        "Transporte y descarga en obra",                # not in catalog
    }
    assert potential_savings(results) == 5040.0


def test_reworded_line_still_matches_catalog():
    r = _review_one("Tornillo autotaladrante estructural 8x200", "ud", 100, 1.10)
    assert r.match.code == "FIJ-TOR-8" and not r.flags


def test_unit_mismatch_is_flagged():
    r = _review_one("Panel CLT 100 mm C24", "ud", 10, 92.0)
    assert any("Unidad" in f for f in r.flags)


def test_price_within_tolerance_not_flagged():
    r = _review_one("Viga laminada GL24h 200x400", "m", 10, 66.0)  # +5.6%
    assert r.deviation < 0.08 and not r.flags
