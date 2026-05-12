from app.extract import extract_text_from_pdf_bytes, strip_html


def _make_pdf_bytes() -> bytes:
    # Minimal valid PDF with text "Hello PDF World" using pypdf-free approach:
    # we use reportlab if available, else a hand-crafted PDF.
    try:
        from reportlab.pdfgen import canvas
        from io import BytesIO
        buf = BytesIO()
        c = canvas.Canvas(buf)
        c.drawString(100, 750, "Hello PDF World")
        c.save()
        return buf.getvalue()
    except ImportError:
        # Hand-crafted minimal PDF (works with pypdf).
        return (
            b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
            b"2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj\n"
            b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]"
            b"/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj\n"
            b"4 0 obj<</Length 44>>stream\nBT /F1 12 Tf 100 700 Td "
            b"(Hello PDF World) Tj ET\nendstream endobj\n"
            b"5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\n"
            b"xref\n0 6\n0000000000 65535 f\n"
            b"0000000010 00000 n\n0000000053 00000 n\n"
            b"0000000098 00000 n\n0000000183 00000 n\n0000000254 00000 n\n"
            b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n320\n%%EOF"
        )


def test_extract_text_from_pdf_bytes():
    text = extract_text_from_pdf_bytes(_make_pdf_bytes())
    assert "Hello PDF World" in text


def test_strip_html_basic():
    html = "<p>Hello <b>world</b></p><script>alert(1)</script>"
    assert strip_html(html) == "Hello world"


def test_strip_html_preserves_paragraph_breaks():
    html = "<p>One.</p><p>Two.</p>"
    out = strip_html(html)
    assert "One." in out and "Two." in out
    # paragraph break preserved as newline
    assert "\n" in out


def test_strip_html_handles_empty():
    assert strip_html("") == ""
