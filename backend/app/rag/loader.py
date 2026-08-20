from pathlib import Path

from pypdf import PdfReader
from docx import Document


SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".md",
    ".py",
    ".js",
    ".ts",
    ".json",
    ".yaml",
    ".yml",
}


def load_document(file_path: str | Path) -> str:
    """
    Load a supported document and return its text.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Document not found: {path}"
        )

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported document type: {extension}"
        )

    # ----------------------------------------
    # PDF
    # ----------------------------------------

    if extension == ".pdf":
        return _load_pdf(path)

    # ----------------------------------------
    # DOCX
    # ----------------------------------------

    if extension == ".docx":
        return _load_docx(path)

    # ----------------------------------------
    # Text / Code / Markdown / JSON / YAML
    # ----------------------------------------

    return _load_text(path)


def _load_pdf(path: Path) -> str:
    """
    Extract text from a PDF.
    """

    reader = PdfReader(str(path))

    pages = []

    for page in reader.pages:
        text = page.extract_text()

        if text:
            pages.append(text)

    return "\n\n".join(pages).strip()


def _load_docx(path: Path) -> str:
    """
    Extract text from a DOCX document.
    """

    document = Document(str(path))

    paragraphs = []

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()

        if text:
            paragraphs.append(text)

    return "\n\n".join(paragraphs).strip()


def _load_text(path: Path) -> str:
    """
    Load plain-text based files.
    """

    return path.read_text(
        encoding="utf-8",
        errors="ignore",
    ).strip()