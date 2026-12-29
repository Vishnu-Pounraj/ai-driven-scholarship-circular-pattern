import hashlib
import io
import re

import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader
from pypdf.errors import PdfReadError, PdfStreamError


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text_from_pdf(file_bytes: bytes) -> tuple[str, int]:
    """Extract page-marked text from a PDF using lightweight pypdf."""
    if not file_bytes:
        raise ValueError("The uploaded PDF file is empty.")
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        if reader.is_encrypted:
            raise ValueError("This PDF is password-protected. Please upload an unlocked PDF.")
        pages: list[str] = []
        for idx, page in enumerate(reader.pages, start=1):
            try:
                page_text = (page.extract_text() or "").strip()
            except Exception:
                page_text = ""
            if page_text:
                pages.append(f"[PAGE {idx}]\n{clean_text(page_text)}")
    except ValueError:
        raise
    except (PdfReadError, PdfStreamError, Exception) as exc:
        raise ValueError(f"Invalid or corrupted PDF file: {exc}") from exc

    combined = "\n\n".join(pages).strip()
    if not combined:
        raise ValueError(
            "No selectable text was found in this PDF. It may be a scanned image PDF; "
            "please paste the circular text directly or upload a text-based PDF."
        )
    return combined, len(reader.pages)


def fetch_text_from_url(url: str) -> tuple[str, str]:
    """Fetch and clean main text content from a public scholarship webpage."""
    if not url.startswith(("http://", "https://")):
        raise ValueError("URL must start with http:// or https://")

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (compatible; ScholarshipCircularParser/1.0; +http://localhost)"
        )
    }
    with httpx.Client(timeout=15.0, follow_redirects=True) as client:
        response = client.get(url, headers=headers)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "").lower()

        if "application/pdf" in content_type or url.lower().endswith(".pdf"):
            text, _ = extract_text_from_pdf(response.content)
            title = url.rstrip("/").split("/")[-1] or "Scholarship PDF"
            return clean_text(text), title

        html = response.text

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "svg"]):
        tag.decompose()

    title = (soup.title.string.strip() if soup.title and soup.title.string else "") or url
    main_container = soup.find("main") or soup.find("article") or soup.body or soup
    raw = main_container.get_text(separator="\n")
    cleaned = clean_text(raw)
    if len(cleaned) < 40:
        raise ValueError("Could not extract sufficient text from the provided URL.")
    return f"[PAGE 1]\n{cleaned}", title[:250]
