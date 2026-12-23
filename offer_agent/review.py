"""Steps 2-3: match each line to our catalog, then check it against what other sites paid."""
import csv
import re
import statistics
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path
from typing import List, Optional

from .models import Offer, OfferLine

MATCH_THRESHOLD = 0.45      # below this a person confirms the match
PRICE_TOLERANCE = 0.08      # flag lines more than 8% above the median paid on other sites
ARITH_TOLERANCE = 0.01      # EUR


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]+", " ", text)


def _tokens(text: str) -> set:
    return set(_norm(text).split())


@dataclass
class CatalogItem:
    code: str
    name: str
    unit: str
    keywords: str


@dataclass
class LineReview:
    line: OfferLine
    match: Optional[CatalogItem]
    match_score: float
    benchmark: Optional[float] = None
    benchmark_sites: List[str] = field(default_factory=list)
    deviation: Optional[float] = None
    flags: List[str] = field(default_factory=list)

    @property
    def needs_review(self) -> bool:
        return bool(self.flags)


def load_catalog(path: Path) -> List[CatalogItem]:
    with path.open(newline="", encoding="utf-8") as f:
        return [CatalogItem(**row) for row in csv.DictReader(f)]


def load_history(path: Path) -> List[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return [dict(row, unit_price=float(row["unit_price"])) for row in csv.DictReader(f)]


def score(line: OfferLine, item: CatalogItem) -> float:
    """Blend of keyword overlap (handles reordered words) and fuzzy similarity (handles typos)."""
    a, b = _tokens(line.description), _tokens(item.name + " " + item.keywords)
    overlap = len(a & b) / max(len(a), 1)
    fuzzy = SequenceMatcher(None, _norm(line.description), _norm(item.name)).ratio()
    unit_bonus = 0.1 if line.unit.lower() == item.unit.lower() else -0.2
    return round(0.65 * overlap + 0.35 * fuzzy + unit_bonus, 3)


def review(offer: Offer, catalog: List[CatalogItem], history: List[dict]) -> List[LineReview]:
    results = []
    for line in offer.lines:
        best = max(catalog, key=lambda item: score(line, item))
        s = score(line, best)
        r = LineReview(line=line, match=best if s >= MATCH_THRESHOLD else None, match_score=s)

        expected = round(line.quantity * line.unit_price, 2)
        if abs(expected - line.line_total) > ARITH_TOLERANCE:
            r.flags.append(f"Importe incorrecto: {line.quantity:g} x {line.unit_price:.2f} = {expected:.2f}, la oferta dice {line.line_total:.2f}")

        if r.match is None:
            r.flags.append("Sin partida en catalogo: confirmar a mano")
        else:
            if line.unit.lower() != r.match.unit.lower():
                r.flags.append(f"Unidad distinta: oferta en {line.unit}, catalogo en {r.match.unit}")
            prices = [h for h in history if h["code"] == r.match.code]
            if prices:
                r.benchmark = round(statistics.median(h["unit_price"] for h in prices), 2)
                r.benchmark_sites = sorted({h["site"] for h in prices})
                r.deviation = round(line.unit_price / r.benchmark - 1, 3)
                if r.deviation > PRICE_TOLERANCE:
                    r.flags.append(f"Precio {r.deviation:+.0%} sobre la mediana de otras obras ({r.benchmark:.2f})")
        results.append(r)
    return results


def potential_savings(results: List[LineReview]) -> float:
    return round(sum(
        (r.line.unit_price - r.benchmark) * r.line.quantity
        for r in results if r.benchmark is not None and r.deviation and r.deviation > PRICE_TOLERANCE
    ), 2)
