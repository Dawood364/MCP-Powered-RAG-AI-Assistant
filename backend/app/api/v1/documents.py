from pathlib import Path
import shutil
import uuid

from fastapi import (
    APIRouter,
    File,
    UploadFile,
    HTTPException,
)

from app.rag.ingest import ingest_document
from app.rag.vector_store import vector_store


router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


# ============================================================
# UPLOAD DIRECTORY
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

UPLOAD_DIR = (
    PROJECT_ROOT / "data" / "uploads"
)

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# ALLOWED FILE TYPES
# ============================================================

ALLOWED_EXTENSIONS = {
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


# ============================================================
# UPLOAD DOCUMENT
# ============================================================

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
):
    """
    Upload a document, save it permanently,
    ingest it into ChromaDB, and return metadata.
    """

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required.",
        )

    original_filename = Path(
        file.filename
    ).name

    extension = Path(
        original_filename
    ).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file type: {extension}"
            ),
        )

    # ========================================================
    # CREATE UNIQUE STORED FILE
    # ========================================================

    file_id = uuid.uuid4().hex

    saved_filename = (
        f"{file_id}{extension}"
    )

    file_path = (
        UPLOAD_DIR / saved_filename
    )

    # ========================================================
    # SAVE FILE
    # ========================================================

    try:

        with file_path.open("wb") as buffer:

            shutil.copyfileobj(
                file.file,
                buffer,
            )

    except Exception as exc:

        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=(
                f"Could not save file: {exc}"
            ),
        ) from exc

    # ========================================================
    # INGEST DOCUMENT
    # ========================================================

    try:

        result = ingest_document(
            file_path=str(file_path),
            source=original_filename,
            stored_filename=saved_filename,
        )

    except Exception as exc:

        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=(
                f"Document ingestion failed: {exc}"
            ),
        ) from exc

    # ========================================================
    # ALREADY INDEXED
    # ========================================================

    already_indexed = bool(
        result.get(
            "already_indexed",
            False,
        )
    )

    if already_indexed:

        if file_path.exists():
            file_path.unlink()

        return {
            "success": True,
            "filename": original_filename,
            "stored_as": None,
            "chunks": 0,
            "already_indexed": True,
            "message": (
                "Document is already indexed."
            ),
        }

    # ========================================================
    # SUCCESS
    # ========================================================

    return {
        "success": True,
        "filename": original_filename,
        "stored_as": saved_filename,
        "chunks": result.get(
            "chunks",
            0,
        ),
        "already_indexed": False,
        "message": (
            "Document uploaded and indexed "
            "successfully."
        ),
    }


# ============================================================
# LIST INDEXED DOCUMENTS
# ============================================================

@router.get("")
async def list_documents():
    """
    Return all documents currently indexed.
    """

    try:

        documents = (
            vector_store.list_documents()
        )

        documents.sort(
            key=lambda item: (
                item.get("uploaded_at")
                or ""
            ),
            reverse=True,
        )

        return {
            "success": True,
            "documents": documents,
            "count": len(documents),
        }

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Could not load documents: {exc}"
            ),
        ) from exc


# ============================================================
# DELETE DOCUMENT
# ============================================================

@router.delete("/{source}")
async def delete_document(
    source: str,
):
    """
    Permanently delete a document.

    Deletes BOTH:

    1. ChromaDB chunks
    2. Physical uploaded file
    """

    if not source or not source.strip():
        raise HTTPException(
            status_code=400,
            detail="Document source is required.",
        )

    source = Path(source).name.strip()

    if not source:
        raise HTTPException(
            status_code=400,
            detail="Invalid document source.",
        )

    # ========================================================
    # FIND DOCUMENT
    # ========================================================

    document = vector_store.get_document(
        source
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Document '{source}' was not found."
            ),
        )

    stored_filename = (
        document.get("stored_filename")
    )

    # ========================================================
    # DELETE FROM CHROMADB
    # ========================================================

    try:

        vector_store.delete_source(
            source
        )

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Could not delete document "
                f"from vector database: {exc}"
            ),
        ) from exc

    # ========================================================
    # DELETE PHYSICAL FILE
    # ========================================================

    physical_file_deleted = False

    if stored_filename:

        physical_path = (
            UPLOAD_DIR /
            Path(stored_filename).name
        )

        try:

            if physical_path.exists():

                physical_path.unlink()

                physical_file_deleted = True

        except Exception as exc:

            # Chroma data is already deleted.
            # Tell frontend that physical cleanup failed.
            raise HTTPException(
                status_code=500,
                detail=(
                    "Document was removed from the "
                    "vector database, but the physical "
                    f"file could not be deleted: {exc}"
                ),
            ) from exc

    # ========================================================
    # SUCCESS
    # ========================================================

    return {
        "success": True,
        "filename": source,
        "physical_file_deleted": (
            physical_file_deleted
        ),
        "message": (
            f"{source} was permanently deleted."
        ),
    }