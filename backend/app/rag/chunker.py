from dataclasses import dataclass
import re


@dataclass
class DocumentChunk:
    """
    Represents one searchable piece of a document.
    """

    text: str
    chunk_index: int


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
) -> list[DocumentChunk]:
    """
    Split document text into overlapping chunks.

    Args:
        text:
            Full document text.

        chunk_size:
            Maximum approximate number of characters per chunk.

        chunk_overlap:
            Number of characters shared between neighboring chunks.

    Returns:
        A list of DocumentChunk objects.
    """

    if not text or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError(
            "chunk_size must be greater than 0."
        )

    if chunk_overlap < 0:
        raise ValueError(
            "chunk_overlap cannot be negative."
        )

    if chunk_overlap >= chunk_size:
        raise ValueError(
            "chunk_overlap must be smaller than chunk_size."
        )

    # Normalize whitespace
    text = re.sub(
        r"[ \t]+",
        " ",
        text,
    )

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text,
    ).strip()

    # Split document into paragraphs first
    paragraphs = [
        paragraph.strip()
        for paragraph in text.split("\n\n")
        if paragraph.strip()
    ]

    chunks: list[DocumentChunk] = []

    current_chunk = ""

    for paragraph in paragraphs:

        # ----------------------------------------
        # Paragraph fits into current chunk
        # ----------------------------------------

        if len(current_chunk) + len(paragraph) + 2 <= chunk_size:

            if current_chunk:
                current_chunk += "\n\n"

            current_chunk += paragraph
            continue

        # ----------------------------------------
        # Save current chunk
        # ----------------------------------------

        if current_chunk:
            chunks.append(
                DocumentChunk(
                    text=current_chunk.strip(),
                    chunk_index=len(chunks),
                )
            )

        # ----------------------------------------
        # Handle very large paragraphs
        # ----------------------------------------

        if len(paragraph) > chunk_size:

            paragraph_chunks = _split_large_text(
                paragraph,
                chunk_size,
                chunk_overlap,
            )

            for piece in paragraph_chunks:
                chunks.append(
                    DocumentChunk(
                        text=piece.strip(),
                        chunk_index=len(chunks),
                    )
                )

            current_chunk = ""

        else:

            # ------------------------------------
            # Start next chunk
            # ------------------------------------

            overlap_text = ""

            if chunk_overlap > 0 and current_chunk:
                overlap_text = current_chunk[
                    -chunk_overlap:
                ]

            if overlap_text:
                current_chunk = (
                    overlap_text
                    + "\n\n"
                    + paragraph
                )
            else:
                current_chunk = paragraph

    # ----------------------------------------
    # Add final chunk
    # ----------------------------------------

    if current_chunk.strip():
        chunks.append(
            DocumentChunk(
                text=current_chunk.strip(),
                chunk_index=len(chunks),
            )
        )

    return chunks


def _split_large_text(
    text: str,
    chunk_size: int,
    chunk_overlap: int,
) -> list[str]:
    """
    Split a paragraph that is larger than chunk_size.
    """

    chunks: list[str] = []

    start = 0
    text_length = len(text)

    while start < text_length:

        end = min(
            start + chunk_size,
            text_length,
        )

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        start = end - chunk_overlap

    return chunks