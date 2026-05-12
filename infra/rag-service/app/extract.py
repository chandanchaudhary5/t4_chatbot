from io import BytesIO
from pypdf import PdfReader
from bs4 import BeautifulSoup


def extract_text_from_pdf_bytes(data: bytes) -> str:
    reader = PdfReader(BytesIO(data))
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return "\n".join(p for p in pages if p.strip())


def strip_html(html: str) -> str:
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    # Convert <p>, <br>, <li>, headings to newline-separated text.
    for block in soup.find_all(["p", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "div"]):
        block.append("\n")
    text = soup.get_text(separator=" ")
    # Collapse whitespace within lines, keep line breaks.
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return "\n".join(line for line in lines if line)
