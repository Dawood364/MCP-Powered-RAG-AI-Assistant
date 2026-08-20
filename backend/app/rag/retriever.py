from typing import Any

from app.rag.vector_store import vector_store


class Retriever:
    """
    Reliable RAG retriever.

    Responsibilities:
    - Search persistent uploaded documents
    - Restrict search to a selected document
    - Automatically use the latest document when requested
    - List indexed documents
    - Retrieve multiple relevant chunks
    - Filter invalid results
    - Remove duplicate chunks
    - Keep strongest matches first
    - Build compact LLM context

    IMPORTANT:
    ChromaDB distance values depend on the embedding model.
    Therefore this retriever uses a forgiving threshold and
    always has a fallback to the strongest available result.
    """

    def __init__(
        self,
        top_k: int = 8,
        relevance_threshold: float = 2.0,
    ) -> None:

        self.top_k = max(
            1,
            int(top_k),
        )

        self.relevance_threshold = float(
            relevance_threshold
        )

    # ============================================================
    # GET LATEST SOURCE
    # ============================================================

    def get_latest_source(
        self,
    ) -> str | None:
        """
        Return the most recently indexed document.
        """

        try:

            source = (
                vector_store.get_latest_document()
            )

            if not source:
                return None

            return str(source).strip() or None

        except Exception as exc:

            print(
                "Retriever latest-source error:",
                type(exc).__name__,
                str(exc),
            )

            return None

    # ============================================================
    # LIST DOCUMENTS
    # ============================================================

    def list_documents(
        self,
    ) -> list[dict[str, Any]]:
        """
        Return all documents currently stored in ChromaDB.

        This is important after application restart because
        documents are persistent.
        """

        try:

            documents = (
                vector_store.list_documents()
            )

            if not documents:
                return []

            return documents

        except Exception as exc:

            print(
                "Retriever list-documents error:",
                type(exc).__name__,
                str(exc),
            )

            return []

    # ============================================================
    # DOCUMENT EXISTS
    # ============================================================

    def document_exists(
        self,
        source: str,
    ) -> bool:
        """
        Check whether a source document is indexed.
        """

        if not source or not source.strip():
            return False

        source = source.strip()

        try:

            document = (
                vector_store.get_document(
                    source
                )
            )

            return document is not None

        except Exception as exc:

            print(
                "Retriever document-exists error:",
                type(exc).__name__,
                str(exc),
            )

            return False

    # ============================================================
    # RETRIEVE
    # ============================================================

    async def retrieve(
        self,
        query: str,
        source: str | None = None,
        use_latest: bool = False,
    ) -> list[dict[str, Any]]:
        """
        Retrieve the strongest document chunks.

        Parameters
        ----------
        query:
            User question.

        source:
            Exact document filename to search.

        use_latest:
            If True and source is not provided, use the latest
            indexed document.

        IMPORTANT:
        If source is provided, ONLY that source is searched.
        """

        # --------------------------------------------------------
        # Validate query
        # --------------------------------------------------------

        if not query or not query.strip():
            return []

        query = query.strip()

        # --------------------------------------------------------
        # Determine source
        # --------------------------------------------------------

        selected_source: str | None = None

        if source and source.strip():

            selected_source = source.strip()

        elif use_latest:

            selected_source = (
                self.get_latest_source()
            )

            if not selected_source:
                return []

        # --------------------------------------------------------
        # Search vector store
        # --------------------------------------------------------

        try:

            results = vector_store.search(
                query=query,
                top_k=self.top_k,
                source=selected_source,
            )

        except Exception as exc:

            print(
                "Retriever search error:",
                type(exc).__name__,
                str(exc),
            )

            return []

        if not results:
            return []

        # --------------------------------------------------------
        # Validate results
        # --------------------------------------------------------

        valid_results: list[
            dict[str, Any]
        ] = []

        for result in results:

            if not isinstance(
                result,
                dict,
            ):
                continue

            # ----------------------------------------------------
            # Source protection
            # ----------------------------------------------------

            if selected_source:

                result_source = result.get(
                    "source"
                )

                if (
                    result_source
                    != selected_source
                ):
                    continue

            # ----------------------------------------------------
            # Validate text
            # ----------------------------------------------------

            text = result.get(
                "text",
                "",
            )

            if text is None:
                continue

            text = str(text).strip()

            if not text:
                continue

            result["text"] = text

            # ----------------------------------------------------
            # Validate distance
            # ----------------------------------------------------

            distance = result.get(
                "distance"
            )

            if distance is None:

                result["distance"] = (
                    float("inf")
                )

                valid_results.append(
                    result
                )

                continue

            try:

                distance = float(
                    distance
                )

            except (
                TypeError,
                ValueError,
            ):

                continue

            result["distance"] = distance

            # ----------------------------------------------------
            # Relevance filtering
            # ----------------------------------------------------

            if (
                distance
                <= self.relevance_threshold
            ):

                valid_results.append(
                    result
                )

        # --------------------------------------------------------
        # Fallback
        #
        # If every result failed the threshold, do NOT return
        # nothing. Keep the strongest available results.
        #
        # This prevents valid CV information from disappearing
        # simply because the embedding distance is slightly
        # higher than the threshold.
        # --------------------------------------------------------

        if not valid_results:

            fallback_results: list[
                dict[str, Any]
            ] = []

            for result in results:

                if not isinstance(
                    result,
                    dict,
                ):
                    continue

                if selected_source:

                    if (
                        result.get("source")
                        != selected_source
                    ):
                        continue

                text = result.get(
                    "text",
                    "",
                )

                if not text:
                    continue

                text = str(text).strip()

                if not text:
                    continue

                result["text"] = text

                distance = result.get(
                    "distance"
                )

                try:

                    if distance is None:
                        distance_value = float(
                            "inf"
                        )
                    else:
                        distance_value = float(
                            distance
                        )

                except (
                    TypeError,
                    ValueError,
                ):

                    distance_value = float(
                        "inf"
                    )

                result["distance"] = (
                    distance_value
                )

                fallback_results.append(
                    result
                )

            if not fallback_results:
                return []

            fallback_results.sort(
                key=lambda item: item.get(
                    "distance",
                    float("inf"),
                )
            )

            valid_results = fallback_results

        # --------------------------------------------------------
        # Sort strongest first
        #
        # Lower Chroma distance = stronger match.
        # --------------------------------------------------------

        valid_results.sort(
            key=lambda item: item.get(
                "distance",
                float("inf"),
            )
        )

        # --------------------------------------------------------
        # Remove duplicate text
        # --------------------------------------------------------

        unique_results: list[
            dict[str, Any]
        ] = []

        seen: set[str] = set()

        for result in valid_results:

            text = result.get(
                "text",
                "",
            )

            normalized = " ".join(
                text.split()
            ).strip().lower()

            if not normalized:
                continue

            if normalized in seen:
                continue

            seen.add(
                normalized
            )

            unique_results.append(
                result
            )

            if (
                len(unique_results)
                >= self.top_k
            ):
                break

        return unique_results

    # ============================================================
    # GET CONTEXT
    # ============================================================

    async def get_context(
        self,
        query: str,
        source: str | None = None,
        use_latest: bool = False,
    ) -> str:
        """
        Retrieve relevant chunks and build the context
        supplied to the LLM.
        """

        results = await self.retrieve(
            query=query,
            source=source,
            use_latest=use_latest,
        )

        if not results:
            return ""

        context_parts: list[str] = []

        for index, result in enumerate(
            results,
            start=1,
        ):

            source_name = result.get(
                "source",
                "unknown",
            )

            text = result.get(
                "text",
                "",
            )

            if not text:
                continue

            text = str(text).strip()

            if not text:
                continue

            chunk_index = result.get(
                "chunk_index"
            )

            distance = result.get(
                "distance"
            )

            context_parts.append(
                f"[Document Chunk {index}]\n"
                f"Source: {source_name}\n"
                f"Chunk Index: {chunk_index}\n"
                f"Distance: {distance}\n"
                f"{text}"
            )

        if not context_parts:
            return ""

        return "\n\n".join(
            context_parts
        )


# ================================================================
# GLOBAL RETRIEVER
# ================================================================

retriever = Retriever(
    top_k=8,
    relevance_threshold=2.0,
)