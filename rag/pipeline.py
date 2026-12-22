
import hashlib
import re

from urllib.parse import urlsplit, urlunsplit

from rag.chunker import chunk_text
from rag.vector_store import VectorStore
from rag.reranker import Reranker


class RAGPipeline:

    def __init__(
        self,
        db_path: str = "./chroma_db",
        collection_name: str = "web_research",
        enable_reranking: bool = True,
    ):
        self.vector_store = VectorStore(
            db_path=db_path,
            collection_name=collection_name,
        )

        self.enable_reranking = enable_reranking

        self.reranker = (
            Reranker()
            if enable_reranking
            else None
        )

    def normalize_url(self, url: str) -> str:
        parsed = urlsplit(url.strip())

        return urlunsplit((
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path or "/",
            parsed.query,
            "",
        ))

    def generate_document_id(self, url: str) -> str:
        normalized_url = self.normalize_url(url)

        return hashlib.sha256(
            normalized_url.encode("utf-8")
        ).hexdigest()

    def generate_content_hash(self, content: str) -> str:
        normalized_content = content.strip()

        return hashlib.sha256(
            normalized_content.encode("utf-8")
        ).hexdigest()

    def ingest_document(
        self,
        title: str,
        url: str,
        content: str,
    ) -> int:

        if not url.strip():
            raise ValueError("URL cannot be empty")

        if not content.strip():
            print("No content to ingest.")
            return 0

        document_id = self.generate_document_id(url)
        content_hash = self.generate_content_hash(content)

        existing_hash = self.vector_store.get_document_hash(
            document_id
        )

        if existing_hash == content_hash:
            print("Document unchanged. Skipping ingestion.")
            return 0

        if existing_hash is not None:
            print("Document content changed. Replacing old chunks.")

        self.vector_store.delete_document(
            document_id=document_id,
            legacy_url=url,
        )

        chunks = chunk_text(
            content,
            chunk_size=1000,
            overlap=200,
        )

        if not chunks:
            return 0

        ids = []
        metadatas = []

        for index, chunk in enumerate(chunks):

            raw_id = f"{document_id}:{index}"

            chunk_id = hashlib.sha256(
                raw_id.encode("utf-8")
            ).hexdigest()

            ids.append(chunk_id)

            metadatas.append({
                "title": title,
                "url": url,
                "document_id": document_id,
                "content_hash": content_hash,
                "chunk_index": index,
                "document_type": "research",
            })

        self.vector_store.add_documents(
            chunks=chunks,
            metadatas=metadatas,
            ids=ids,
        )

        print("Document ingestion completed.")
        print("Chunks created:", len(chunks))

        return len(chunks)

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        document_type: str | None = None,
        url: str | None = None,
        title: str | None = None,
        candidate_k: int = 20,
        max_distance: float | None = 0.8,
    ) -> list[dict]:

        if not query.strip():
            raise ValueError("Query cannot be empty")

        if top_k <= 0:
            return []

        filters = {}

        if document_type:
            filters["document_type"] = document_type

        if url:
            filters["url"] = url

        if title:
            filters["title"] = title

        # Stage 1: Retrieve candidate chunks from ChromaDB.
        candidates = self.vector_store.search(
            query=query,
            top_k=max(top_k, candidate_k),
            filters=filters or None,
        )

        # Stage 2: Apply similarity-distance threshold.
        if max_distance is not None:
            candidates = [
                item
                for item in candidates
                if item["distance"] <= max_distance
            ]

        # Stage 3: Remove exact duplicate chunks.
        unique_candidates = []
        seen = set()

        for item in candidates:

            normalized = re.sub(
                r"\s+",
                " ",
                item["content"].strip().lower(),
            )

            if normalized in seen:
                continue

            seen.add(normalized)
            unique_candidates.append(item)

        if not unique_candidates:
            return []

        # Stage 4: Rerank candidates.
        if self.enable_reranking:
            ranked = self.reranker.rerank(
                query=query,
                documents=unique_candidates,
            )
        else:
            ranked = unique_candidates

        # Stage 5: Return the best results.
        return ranked[:top_k]
