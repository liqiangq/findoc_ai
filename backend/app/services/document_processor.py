import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PageText:
    page_number: int
    text: str


@dataclass(frozen=True)
class DocumentChunk:
    text: str
    page_number: int
    chunk_index: int


def extract_pages(path: Path) -> list[PageText]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _extract_pdf_pages(path)
    if suffix in {".txt", ".md"}:
        return _extract_text_pages(path)
    raise ValueError("Unsupported file type. Upload a PDF, TXT, or MD file.")


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_pages(
    pages: list[PageText],
    chunk_size: int,
    chunk_overlap: int,
) -> list[DocumentChunk]:
    chunks: list[DocumentChunk] = []
    chunk_index = 0

    for page in pages:
        text = clean_text(page.text)
        if not text:
            continue

        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):
                boundary = max(text.rfind(". ", start, end), text.rfind("\n", start, end))
                if boundary > start + int(chunk_size * 0.55):
                    end = boundary + 1

            chunk = clean_text(text[start:end])
            if chunk:
                chunks.append(
                    DocumentChunk(
                        text=chunk,
                        page_number=page.page_number,
                        chunk_index=chunk_index,
                    )
                )
                chunk_index += 1

            if end >= len(text):
                break
            start = max(end - chunk_overlap, start + 1)

    return chunks


def _extract_pdf_pages(path: Path) -> list[PageText]:
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("PyMuPDF is required to process PDF documents.") from exc

    pages: list[PageText] = []
    with fitz.open(path) as document:
        for index, page in enumerate(document, start=1):
            pages.append(PageText(page_number=index, text=page.get_text("text")))
    return pages


def _extract_text_pages(path: Path) -> list[PageText]:
    return [PageText(page_number=1, text=path.read_text(encoding="utf-8", errors="ignore"))]
