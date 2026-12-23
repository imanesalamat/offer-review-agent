"""Generate the sample supplier offer PDF used by the demo (samples/oferta_maderas_norte.pdf)."""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

LINES = [
    # description, unit, quantity, unit price, line total
    ("Panel contralaminado CLT 100mm calidad C24", "m2", 420, 104.00, 43680.00),
    ("Panel CLT 140 mm C24 vista industrial", "m2", 180, 119.00, 21420.00),
    ("Viga laminada GL24h 200x400", "m", 96, 63.50, 6096.00),
    ("Tornillo estructural autotaladrante 8x200", "ud", 6000, 1.12, 6720.00),
    ("Escuadra angular de anclaje 90mm", "ud", 850, 3.45, 2932.50),
    ("Lamina impermeable transpirable", "m2", 600, 4.30, 2850.00),
    ("Transporte y descarga en obra", "ud", 1, 1800.00, 1800.00),
]


def main(out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(out), pagesize=A4)
    _, h = A4
    y = h - 60
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "MADERAS NORTE S.L. - OFERTA COMERCIAL")
    c.setFont("Helvetica", 10)
    y -= 20
    c.drawString(50, y, "Oferta n.: OF-2026-1187    Fecha: 15/12/2026    Validez: 30 dias")
    y -= 14
    c.drawString(50, y, "Cliente: Obra Poblenou - Edificio residencial 24 viviendas")
    y -= 14
    c.drawString(50, y, "Moneda: EUR    Precios sin IVA")
    y -= 30
    c.setFont("Helvetica-Bold", 9)
    for x, t in [(50, "Descripcion"), (330, "Ud"), (370, "Cantidad"), (440, "Precio"), (500, "Importe")]:
        c.drawString(x, y, t)
    c.setFont("Helvetica", 9)
    for desc, unit, qty, price, total in LINES:
        y -= 16
        c.drawString(50, y, desc)
        c.drawString(330, y, unit)
        c.drawRightString(420, y, f"{qty}")
        c.drawRightString(480, y, f"{price:.2f}")
        c.drawRightString(550, y, f"{total:.2f}")
    y -= 30
    c.setFont("Helvetica-Bold", 10)
    c.drawRightString(550, y, f"TOTAL (sin IVA): {sum(l[4] for l in LINES):.2f} EUR")
    y -= 30
    c.setFont("Helvetica", 8)
    c.drawString(50, y, "Forma de pago: 60 dias fecha factura. Portes incluidos en partida de transporte.")
    c.save()


if __name__ == "__main__":
    main(Path(__file__).resolve().parent.parent / "samples" / "oferta_maderas_norte.pdf")
