"""Usage:
    python -m offer_agent samples/oferta_maderas_norte.pdf --demo   # no API key needed
    python -m offer_agent path/to/oferta.pdf                        # reads the PDF with Claude
"""
import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .extract import extract_demo, extract_with_claude
from .review import load_catalog, load_history, potential_savings, review

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    p = argparse.ArgumentParser(description="Review a supplier offer PDF against the catalog and past prices")
    p.add_argument("pdf", type=Path)
    p.add_argument("--demo", action="store_true", help="parse the bundled sample locally, no API call")
    p.add_argument("--catalog", type=Path, default=ROOT / "data" / "catalog.csv")
    p.add_argument("--history", type=Path, default=ROOT / "data" / "price_history.csv")
    p.add_argument("--json", type=Path, help="also write the full review as JSON")
    args = p.parse_args()

    offer = extract_demo(args.pdf) if args.demo else extract_with_claude(args.pdf)
    results = review(offer, load_catalog(args.catalog), load_history(args.history))

    print(f"\n{offer.supplier} | oferta {offer.offer_number} | {offer.date} | {len(offer.lines)} lineas\n")
    for r in results:
        code = r.match.code if r.match else "??"
        bench = f"{r.benchmark:.2f}" if r.benchmark is not None else "-"
        mark = "REVISAR" if r.needs_review else "ok"
        print(f"[{mark:7}] {code:12} {r.line.description[:44]:44} {r.line.unit_price:>9.2f}  ref {bench:>7}")
        for flag in r.flags:
            print(f"           - {flag}")
    flagged = sum(r.needs_review for r in results)
    print(f"\n{flagged}/{len(results)} lineas para revisar. Ahorro potencial si se negocia a la mediana: {potential_savings(results):.2f} EUR\n")

    if args.json:
        args.json.write_text(json.dumps({
            "offer": offer.model_dump(),
            "lines": [asdict(r) | {"needs_review": r.needs_review} for r in results],
            "potential_savings": potential_savings(results),
        }, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
