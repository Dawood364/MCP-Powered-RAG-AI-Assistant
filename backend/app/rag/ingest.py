from pathlib import Path
from typing import Any
from datetime import datetime, timezone
import hashlib

from app.rag.loader import load_document
from app.rag.chunker import chunk_text
from app.rag.vector_store import vector_store


# ============================================================
# FILE HASH
# ============================================================

def calculate_file_hash(
    file_path: str | Path,
) -> str:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {path}"
        )

    sha256 = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


# ============================================================
# INGEST DOCUMENT
# ============================================================

def ingest_document(
    file_path: str | Path,
    source: str | None = None,
    stored_filename: str | None = None,
) -> dict[str, Any]:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Document not found: {path}"
        )

    if not path.is_file():
        raise ValueError(
            f"Path is not a file: {path}"
        )

    # ========================================================
    # SOURCE
    # ========================================================

    document_source = (
        source.strip()
        if source and source.strip()
        else path.name
    )

    # ========================================================
    # PHYSICAL STORED FILENAME
    # ========================================================

    physical_filename = (
        Path(stored_filename).name
        if stored_filename
        else path.name
    )

    # ========================================================
    # FILE HASH
    # ========================================================

    file_hash = calculate_file_hash(
        path
    )

    # ========================================================
    # DUPLICATE CHECK
    # ========================================================

    already_indexed = (
        vector_store.document_exists(
            file_hash
        )
    )

    if already_indexed:

        return {
            "success": True,
            "source": document_source,
            "file_hash": file_hash,
            "chunks": 0,
            "characters": 0,
            "already_indexed": True,
            "message": (
                f"{document_source} is already "
                "indexed."
            ),
        }

    # ========================================================
    # LOAD DOCUMENT
    # ========================================================

    try:

        text = load_document(
            path
        )

    except Exception as exc:

        raise RuntimeError(
            f"Could not load document "
            f"{document_source}: {exc}"
        ) from exc

    if not text:
        raise ValueError(
            f"No text could be extracted from "
            f"{document_source}."
        )

    text = str(text).strip()

    if not text:
        raise ValueError(
            f"No usable text could be extracted "
            f"from {document_source}."
        )

    # ========================================================
    # CHUNK
    # ========================================================

    try:

        chunks = chunk_text(
            text=text,
            chunk_size=1000,
            chunk_overlap=200,
        )

    except Exception as exc:

        raise RuntimeError(
            f"Could not chunk document "
            f"{document_source}: {exc}"
        ) from exc

    if not chunks:
        raise ValueError(
            f"No chunks were created for "
            f"{document_source}."
        )

    # ========================================================
    # REMOVE EMPTY CHUNKS
    # ========================================================

    valid_chunks = []

    for chunk in chunks:

        chunk_text_value = getattr(
            chunk,
            "text",
            "",
        )

        if not chunk_text_value:
            continue

        if not str(
            chunk_text_value
        ).strip():
            continue

        valid_chunks.append(
            chunk
        )

    if not valid_chunks:
        raise ValueError(
            f"All generated chunks were empty "
            f"for {document_source}."
        )

    # ========================================================
    # UPLOAD TIME
    # ========================================================

    uploaded_at = datetime.now(
        timezone.utc
    ).isoformat()

    # ========================================================
    # SAVE TO VECTOR STORE
    # ========================================================

    try:

        count = vector_store.add_chunks(
            chunks=valid_chunks,
            source=document_source,
            file_hash=file_hash,
            uploaded_at=uploaded_at,
            stored_filename=physical_filename,
        )

    except Exception as exc:

        raise RuntimeError(
            f"Could not store document "
            f"{document_source} in vector database: "
            f"{exc}"
        ) from exc

    # ========================================================
    # RESULT
    # ========================================================

    return {
        "success": True,
        "source": document_source,
        "file_hash": file_hash,
        "chunks": count,
        "characters": len(text),
        "uploaded_at": uploaded_at,
        "stored_filename": physical_filename,
        "already_indexed": False,
        "message": (
            f"Successfully ingested "
            f"{document_source} with "
            f"{count} chunks."
        ),
    }