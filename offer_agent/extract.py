"""Step 1: read the offer PDF and turn it into structured line items.

Live mode sends the PDF to Claude and asks for a validated `Offer` object.
Demo mode parses the bundled sample PDF locally so the project runs without an API key.
"""
import base64
import re
from pathlib import Path

from .models import Offer, OfferLine

MODEL = "claude-opus-5-6"

PROMPT = """You are reviewing a construction supplier's offer (oferta) for a procurement team.
Extract every priced line item exactly as the supplier wrote it. Keep descriptions verbatim,
do not merge or split lines, do not correct arithmetic (we check it later), and leave out
subtotals, taxes and the grand total. Include service lines such as transport."""


def extract_with_claude(pdf_path: Path) -> Offer:
    import anthropic  # imported here so demo mode works without the SDK installed

    client = anthropic.Anthropic()
    pdf_b64 = base64.standard_b64encode(pdf_path.read_bytes()).decode()
    response = client.messages.parse(
        model=MODEL,
        max_tokens=16000,
        output_config={"effort": "medium"},
        messages=[{
            "role": "user",
            "content": [
                {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": pdf_b64}},
                {"type": "text", "text": PROMPT},
            ],
        }],
        output_format=Offer,
    )
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise RuntimeError(f"Claude returned no usable extraction (stop_reason={response.stop_reason})")
    return response.parsed_output


_UNITS = {"m2", "m", "ud", "kg"}


def extract_demo(pdf_path: Path) -> Offer:
    """Deterministic parser for the bundled sample layout only (no API call)."""
    from pypdf import PdfReader

    text = "\n".join(page.extract_text() or "" for page in PdfReader(str(pdf_path)).pages)
    rows = [r.strip() for r in text.splitlines() if r.strip()]
    supplier = next((r.split(" - ")[0] for r in rows if "OFERTA" in r), "")
    number = next((m.group(1) for r in rows if (m := re.search(r"Oferta n\.:\s*(\S+)", r))), None)
    date = next((m.group(1) for r in rows if (m := re.search(r"Fecha:\s*(\S+)", r))), None)
    terms = next((r for r in rows if r.startswith("Forma de pago")), None)

    lines = []
    # the sample table prints each cell on its own line: description, unit, quantity, price, amount
    for i in range(len(rows) - 4):
        desc, unit, qty, price, total = rows[i:i + 5]
        if unit in _UNITS and all(re.fullmatch(r"[\d.]+", v) for v in (qty, price, total)):
            lines.append(OfferLine(description=desc, unit=unit, quantity=float(qty),
                                   unit_price=float(price), line_total=float(total)))
    if not lines:
        raise ValueError("Demo parser found no lines: demo mode only reads the bundled sample. Use live mode.")
    return Offer(supplier=supplier, offer_number=number, date=date, payment_terms=terms, lines=lines)
