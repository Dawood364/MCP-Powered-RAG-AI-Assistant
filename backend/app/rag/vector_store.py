from pathlib import Path
from typing import Any

import chromadb

from app.rag.chunker import DocumentChunk
from app.rag.embeddings import embedding_service


class VectorStore:
    """
    Persistent ChromaDB vector store.

    Features:
    - Persistent storage on disk
    - SHA-256 duplicate detection
    - Document/source filtering
    - Semantic search
    - Latest document detection
    - Document listing
    - Document metadata lookup
    - Document deletion
    - Document replacement
    - Collection clearing
    - Survives application restart
    """

    COLLECTION_NAME = "personal_workspace"

    def __init__(self) -> None:

        # ========================================================
        # PROJECT ROOT
        # ========================================================

        # Expected structure:
        #
        # project/
        # ├── backend/
        # │   └── app/
        # │       └── rag/
        # │           └── vector_store.py
        # │
        # └── data/
        #     ├── chroma/
        #     └── uploads/
        #

        project_root = Path(
            __file__
        ).resolve().parents[3]

        self.db_path = (
            project_root
            / "data"
            / "chroma"
        )

        self.db_path.mkdir(
            parents=True,
            exist_ok=True,
        )

        # ========================================================
        # CHROMADB CLIENT
        # ========================================================

        self.client = chromadb.PersistentClient(
            path=str(self.db_path)
        )

        # ========================================================
        # COLLECTION
        # ========================================================

        self.collection = (
            self.client.get_or_create_collection(
                name=self.COLLECTION_NAME,
                metadata={
                    "description": (
                        "AI Personal Workspace RAG documents"
                    )
                },
            )
        )

        print(
            "VectorStore initialized."
        )

        print(
            f"Chroma path: {self.db_path}"
        )

        print(
            f"Stored chunks: "
            f"{self.collection.count()}"
        )

    # ============================================================
    # ADD CHUNKS
    # ============================================================

    def add_chunks(
        self,
        chunks: list[DocumentChunk],
        source: str,
        file_hash: str | None = None,
        uploaded_at: str | None = None,
    ) -> int:
        """
        Add document chunks to ChromaDB.

        Uses deterministic IDs based on file hash and
        chunk index.
        """

        if not chunks:
            return 0

        source = str(
            source
        ).strip()

        if not source:
            raise ValueError(
                "Document source cannot be empty."
            )

        # --------------------------------------------------------
        # Validate chunks
        # --------------------------------------------------------

        texts: list[str] = []

        valid_chunks: list[
            DocumentChunk
        ] = []

        for chunk in chunks:

            text = getattr(
                chunk,
                "text",
                "",
            )

            if not text:
                continue

            text = str(
                text
            ).strip()

            if not text:
                continue

            texts.append(text)

            valid_chunks.append(
                chunk
            )

        if not valid_chunks:
            return 0

        # --------------------------------------------------------
        # Generate embeddings
        # --------------------------------------------------------

        embeddings = (
            embedding_service.embed_chunks(
                valid_chunks
            )
        )

        if not embeddings:
            raise RuntimeError(
                "Embedding service returned no embeddings."
            )

        if len(embeddings) != len(texts):
            raise RuntimeError(
                "Number of embeddings does not match "
                "number of document chunks."
            )

        # --------------------------------------------------------
        # Deterministic IDs
        # --------------------------------------------------------

        id_prefix = (
            str(file_hash).strip()
            if file_hash
            else source
        )

        ids = [
            f"{id_prefix}_{int(chunk.chunk_index)}"
            for chunk in valid_chunks
        ]

        # --------------------------------------------------------
        # Metadata
        # --------------------------------------------------------

        metadatas = [
            {
                "source": source,
                "chunk_index": int(
                    chunk.chunk_index
                ),
                "file_hash": (
                    str(file_hash)
                    if file_hash
                    else ""
                ),
                "uploaded_at": (
                    str(uploaded_at)
                    if uploaded_at
                    else ""
                ),
            }
            for chunk in valid_chunks
        ]

        # --------------------------------------------------------
        # Store
        # --------------------------------------------------------

        self.collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        print(
            f"Indexed document: {source}"
        )

        print(
            f"Chunks added: {len(valid_chunks)}"
        )

        return len(valid_chunks)

    # ============================================================
    # SEARCH
    # ============================================================

    def search(
        self,
        query: str,
        top_k: int = 5,
        source: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Semantic search.

        If source is provided, only that document
        will be searched.
        """

        if not query or not query.strip():
            return []

        query = query.strip()

        total = self.collection.count()

        if total == 0:
            return []

        # --------------------------------------------------------
        # Validate top_k
        # --------------------------------------------------------

        try:
            top_k = int(top_k)
        except (
            TypeError,
            ValueError,
        ):
            top_k = 5

        top_k = max(
            1,
            min(
                top_k,
                total,
            ),
        )

        # --------------------------------------------------------
        # Query embedding
        # --------------------------------------------------------

        try:

            query_embedding = (
                embedding_service.embed_query(
                    query
                )
            )

        except Exception as exc:

            print(
                "Query embedding error:",
                type(exc).__name__,
                str(exc),
            )

            return []

        if not query_embedding:
            return []

        # --------------------------------------------------------
        # Chroma query
        # --------------------------------------------------------

        query_kwargs: dict[
            str,
            Any,
        ] = {
            "query_embeddings": [
                query_embedding
            ],
            "n_results": top_k,
            "include": [
                "documents",
                "metadatas",
                "distances",
            ],
        }

        # --------------------------------------------------------
        # Source filter
        # --------------------------------------------------------

        requested_source = None

        if source and source.strip():

            requested_source = source.strip()

            query_kwargs["where"] = {
                "source": requested_source
            }

        try:

            results = (
                self.collection.query(
                    **query_kwargs
                )
            )

        except Exception as exc:

            print(
                "Chroma search error:",
                type(exc).__name__,
                str(exc),
            )

            return []

        # --------------------------------------------------------
        # Extract
        # --------------------------------------------------------

        documents = (
            results.get(
                "documents",
                [[]],
            )
            or [[]]
        )

        metadatas = (
            results.get(
                "metadatas",
                [[]],
            )
            or [[]]
        )

        distances = (
            results.get(
                "distances",
                [[]],
            )
            or [[]]
        )

        documents = (
            documents[0]
            if documents
            else []
        )

        metadatas = (
            metadatas[0]
            if metadatas
            else []
        )

        distances = (
            distances[0]
            if distances
            else []
        )

        output: list[
            dict[str, Any]
        ] = []

        # --------------------------------------------------------
        # Build results
        # --------------------------------------------------------

        for index, document in enumerate(
            documents
        ):

            if document is None:
                continue

            text = str(
                document
            ).strip()

            if not text:
                continue

            metadata = {}

            if (
                index < len(metadatas)
                and metadatas[index]
            ):
                metadata = (
                    metadatas[index]
                )

            distance = None

            if index < len(distances):
                distance = distances[index]

            result_source = metadata.get(
                "source"
            )

            # ----------------------------------------------------
            # Source safety
            # ----------------------------------------------------

            if requested_source:

                if (
                    result_source
                    != requested_source
                ):
                    continue

            output.append(
                {
                    "text": text,
                    "source": result_source,
                    "chunk_index": metadata.get(
                        "chunk_index"
                    ),
                    "file_hash": metadata.get(
                        "file_hash"
                    ),
                    "uploaded_at": metadata.get(
                        "uploaded_at"
                    ),
                    "distance": distance,
                }
            )

        return output

    # ============================================================
    # GET LATEST DOCUMENT
    # ============================================================

    def get_latest_document(
        self,
    ) -> str | None:
        """
        Return the most recently uploaded document.
        """

        documents = (
            self.list_documents()
        )

        if not documents:
            return None

        documents.sort(
            key=lambda item: (
                item.get(
                    "uploaded_at"
                )
                or ""
            ),
            reverse=True,
        )

        return documents[0].get(
            "source"
        )

    # ============================================================
    # DOCUMENT EXISTS BY HASH
    # ============================================================

    def document_exists(
        self,
        file_hash: str,
    ) -> bool:
        """
        Check whether a SHA-256 file hash already exists.
        """

        if not file_hash:
            return False

        file_hash = str(
            file_hash
        ).strip()

        if not file_hash:
            return False

        try:

            results = (
                self.collection.get(
                    where={
                        "file_hash": file_hash
                    },
                    limit=1,
                )
            )

        except Exception as exc:

            print(
                "Document exists error:",
                type(exc).__name__,
                str(exc),
            )

            return False

        return bool(
            results.get(
                "ids",
                [],
            )
        )

    # ============================================================
    # GET DOCUMENT BY HASH
    # ============================================================

    def get_document_by_hash(
        self,
        file_hash: str,
    ) -> dict[str, Any] | None:
        """
        Return document metadata using its SHA-256 hash.
        """

        if not file_hash:
            return None

        file_hash = str(
            file_hash
        ).strip()

        if not file_hash:
            return None

        try:

            results = (
                self.collection.get(
                    where={
                        "file_hash": file_hash
                    },
                    limit=1,
                    include=[
                        "metadatas"
                    ],
                )
            )

        except Exception as exc:

            print(
                "Get document by hash error:",
                type(exc).__name__,
                str(exc),
            )

            return None

        metadatas = (
            results.get(
                "metadatas",
                [],
            )
            or []
        )

        if not metadatas:
            return None

        metadata = (
            metadatas[0] or {}
        )

        return {
            "source": metadata.get(
                "source"
            ),
            "file_hash": metadata.get(
                "file_hash"
            ),
            "uploaded_at": metadata.get(
                "uploaded_at"
            ),
        }

    # ============================================================
    # LIST DOCUMENTS
    # ============================================================

    def list_documents(
        self,
    ) -> list[dict[str, Any]]:
        """
        Return all unique indexed documents.

        Chroma stores chunks, so chunks belonging to the
        same source are grouped into one document.
        """

        total = (
            self.collection.count()
        )

        if total == 0:
            return []

        try:

            results = (
                self.collection.get(
                    include=[
                        "metadatas"
                    ]
                )
            )

        except Exception as exc:

            print(
                "List documents error:",
                type(exc).__name__,
                str(exc),
            )

            return []

        metadatas = (
            results.get(
                "metadatas",
                [],
            )
            or []
        )

        documents: dict[
            str,
            dict[str, Any],
        ] = {}

        for metadata in metadatas:

            if not metadata:
                continue

            source = metadata.get(
                "source"
            )

            if not source:
                continue

            source = str(
                source
            ).strip()

            if not source:
                continue

            uploaded_at = (
                metadata.get(
                    "uploaded_at"
                )
                or ""
            )

            file_hash = (
                metadata.get(
                    "file_hash"
                )
                or ""
            )

            # ----------------------------------------------------
            # First chunk
            # ----------------------------------------------------

            if source not in documents:

                documents[source] = {
                    "source": source,
                    "file_hash": file_hash,
                    "uploaded_at": uploaded_at,
                    "chunks": 0,
                }

            # ----------------------------------------------------
            # Count chunks
            # ----------------------------------------------------

            documents[source]["chunks"] += 1

            # ----------------------------------------------------
            # Keep newest metadata
            # ----------------------------------------------------

            existing_uploaded_at = (
                documents[source].get(
                    "uploaded_at"
                )
                or ""
            )

            if (
                uploaded_at
                > existing_uploaded_at
            ):

                documents[source][
                    "uploaded_at"
                ] = uploaded_at

                documents[source][
                    "file_hash"
                ] = file_hash

        document_list = list(
            documents.values()
        )

        document_list.sort(
            key=lambda item: (
                item.get(
                    "uploaded_at"
                )
                or ""
            ),
            reverse=True,
        )

        return document_list

    # ============================================================
    # GET DOCUMENT
    # ============================================================

    def get_document(
        self,
        source: str,
    ) -> dict[str, Any] | None:
        """
        Get metadata for a specific document.
        """

        if not source or not source.strip():
            return None

        source = source.strip()

        try:

            results = (
                self.collection.get(
                    where={
                        "source": source
                    },
                    include=[
                        "metadatas"
                    ],
                )
            )

        except Exception as exc:

            print(
                "Get document error:",
                type(exc).__name__,
                str(exc),
            )

            return None

        metadatas = (
            results.get(
                "metadatas",
                [],
            )
            or []
        )

        if not metadatas:
            return None

        newest = max(
            metadatas,
            key=lambda metadata: (
                metadata.get(
                    "uploaded_at"
                )
                or ""
            ),
        )

        return {
            "source": source,
            "file_hash": newest.get(
                "file_hash"
            ),
            "uploaded_at": newest.get(
                "uploaded_at"
            ),
            "chunks": len(
                metadatas
            ),
        }

    # ============================================================
    # DELETE SOURCE
    # ============================================================

    def delete_source(
        self,
        source: str,
    ) -> dict[str, Any]:
        """
        Permanently remove ALL ChromaDB chunks belonging
        to a document source.

        Example:
            delete_source("resume.pdf")

        Returns information about the deleted document.
        """

        if not source or not source.strip():

            raise ValueError(
                "Document source cannot be empty."
            )

        source = source.strip()

        # --------------------------------------------------------
        # Get existing document first
        # --------------------------------------------------------

        document = self.get_document(
            source
        )

        if document is None:

            return {
                "success": False,
                "source": source,
                "deleted": False,
                "chunks_deleted": 0,
                "message": (
                    "Document was not found."
                ),
            }

        chunks_deleted = int(
            document.get(
                "chunks",
                0,
            )
            or 0
        )

        # --------------------------------------------------------
        # Delete all chunks
        # --------------------------------------------------------

        try:

            self.collection.delete(
                where={
                    "source": source
                }
            )

        except Exception as exc:

            raise RuntimeError(
                f"Could not delete document "
                f"{source}: {exc}"
            ) from exc

        print(
            f"Deleted document: {source}"
        )

        print(
            f"Chunks deleted: {chunks_deleted}"
        )

        return {
            "success": True,
            "source": source,
            "deleted": True,
            "chunks_deleted": chunks_deleted,
            "message": (
                f"Document '{source}' deleted "
                "from the vector store."
            ),
        }

    # ============================================================
    # REPLACE SOURCE
    # ============================================================

    def replace_source(
        self,
        source: str,
        chunks: list[DocumentChunk],
        file_hash: str,
        uploaded_at: str | None = None,
    ) -> int:
        """
        Delete an old source and index the new version.
        """

        if not source or not source.strip():

            raise ValueError(
                "Document source cannot be empty."
            )

        source = source.strip()

        self.delete_source(
            source
        )

        return self.add_chunks(
            chunks=chunks,
            source=source,
            file_hash=file_hash,
            uploaded_at=uploaded_at,
        )

    # ============================================================
    # COUNT
    # ============================================================

    def count(self) -> int:
        """
        Return total number of indexed chunks.
        """

        return self.collection.count()

    # ============================================================
    # CLEAR
    # ============================================================

    def clear(self) -> None:
        """
        Delete ALL indexed documents and recreate
        the ChromaDB collection.
        """

        try:

            self.client.delete_collection(
                self.COLLECTION_NAME
            )

        except Exception as exc:

            print(
                "Could not delete collection:",
                exc,
            )

        self.collection = (
            self.client.get_or_create_collection(
                name=self.COLLECTION_NAME,
                metadata={
                    "description": (
                        "AI Personal Workspace RAG documents"
                    )
                },
            )
        )

        print(
            "VectorStore cleared."
        )


# ================================================================
# GLOBAL VECTOR STORE
# ================================================================

vector_store = VectorStore()