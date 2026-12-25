"""Regression check for SIP PDF v1.0.3 (run before accepting style changes)."""
from pathlib import Path
import json
import hashlib
import fitz
from render_pdf import ROOT, render, check_style, metadata

def signature(path):
    with fitz.open(path) as doc:
        pages = []
        for page in doc:
            spans = []
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    for span in line["spans"]:
                        spans.append([span["text"], span["font"], round(span["size"], 2),
                                      [round(x, 2) for x in span["bbox"]], span["color"]])
            pages.append(spans)
        return pages

def main():
    check_style()
    path = render(ROOT / "_editorial/pdf-tests/index.qmd", fixture=True)
    golden = json.loads((ROOT / "_editorial/pdf-tests/geometry.json").read_text(encoding="utf-8"))
    actual = signature(path)
    assert len(actual) == len(golden), "Unexpected page count"
    for i, (page, expected) in enumerate(zip(actual, golden), 1):
        assert len(page) == len(expected), f"Text layout changed on page {i}"
        for got, ref in zip(page, expected):
            assert got[:3] == ref[:3] and got[4] == ref[4], f"Text, font or color changed on page {i}"
            assert max(abs(a-b) for a,b in zip(got[3], ref[3])) <= .35, f"Geometry changed on page {i}"
    with fitz.open(path) as doc:
        full = "\n".join(page.get_text() for page in doc)
        assert "Kuhn, 1962" in full and "Kuhn, T. S. (1962)" in full
        assert "Diagrama de composición" in full and "Tabla de comprobación" in full
        assert all(any("Limelight-Regular" in f[3] for f in page.get_fonts()) for page in doc)
        for page in doc:
            # The v1.0.1 footer symbol is a single vector square paired with
            # the existing SP baseline, not a glyph, raster, or page border.
            logos = [span for block in page.get_text("dict")["blocks"]
                     for line in block.get("lines", []) for span in line["spans"]
                     if span["text"] == "SP" and span["font"] == "Limelight-Regular"
                     and span["origin"][1] > page.rect.height - 50]
            assert len(logos) == 1, f"Missing or duplicated SP footer on page {page.number+1}"
            logo = logos[0]
            mint = (94/255, 230/255, 168/255)
            squares = [d["rect"] for d in page.get_drawings()
                       if d["fill"] and max(abs(a-b) for a,b in zip(d["fill"], mint)) < .003
                       and d["rect"].y0 > page.rect.height - 50
                       and d["rect"].x0 < page.rect.width / 4]
            assert len(squares) == 1, f"Missing or duplicated mint square on page {page.number+1}"
            square = squares[0]
            assert abs(square.width - 3) < .05 and abs(square.height - 3) < .05
            assert abs(square.x0 - logo["bbox"][2] - 1.2) < .05
            assert abs(square.y1 - logo["origin"][1]) < .05
            for f in page.get_fonts():
                assert doc.extract_font(f[0])[3], f"Unembedded font: {f[3]}"
    editorial = render(ROOT / "_editorial/pdf-tests/editorial/index.qmd", fixture=True)
    with fitz.open(editorial) as doc:
        full = "\n".join(page.get_text() for page in doc)
        assert "EDITORIAL" in full and "Resumen" not in full and "Palabras clave" not in full
        assert full.count("CC BY-SA 4.0") == 1 and "Editorial fixture body" in full
        assert "How to cite:" in full
    bilingual = render(ROOT / "_editorial/pdf-tests/editorial-bilingual/index.qmd", fixture=True)
    with fitz.open(bilingual) as doc:
        full = "\n".join(page.get_text() for page in doc)
        assert "Fecha de publicación prevista: 2026-12-25" in full
        assert "(2026)" in full and "(2026-12-25)" not in full
        assert full.count("[Originally written in Spanish.]") == 1
        assert full.count("How to cite:") == 1
        citation = " ".join(full.split("How to cite:", 1)[1].split())
        assert "Editorial bilingüe de prueba / Bilingual editorial fixture." in citation
        assert "Bilingual editorial fixture" in full and "Texto original de prueba." in full
        assert full.count("CC BY-SA 4.0") == 1
    print("PASS: bilingual Editorial, one citation with both titles, full planned date in header and year only in citation.")
    print("PASS: Editorial variant without summary or keywords; date and license retained.")
    print("PASS: frozen style, geometry, typography, native citations, figure, table, links, pagination embedded fonts and exact SP + mint footer logo on every page.")

if __name__ == "__main__":
    main()
