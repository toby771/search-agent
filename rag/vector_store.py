from pathlib import Path

import chromadb

from rag.embeddings import EmbeddingModel

class VectorStore:

    def __init__(
        self,
        db_path: str = "./chroma_db",
        collection_name: str = "web_research",
    ):
        
        self.embedding_model = EmbeddingModel()

        # Persistent database stored on disk
        self.client = chromadb.PersistentClient(
            path=str(Path(db_path))
        )

        # Create collection if it doesn't exist.
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

        print("ChromaDB initialized.")
        print("Collection: ", collection_name)

    # ------------------------------------------
    # Add documents
    # ------------------------------------------

    def add_documents(
        self,
        chunks: list[str],
        metadatas: list[dict],
        ids: list[str],
    ):
        """
        Generate embeddings and store document chunks.
        """

        if not chunks:
            return

        embeddings = self.embedding_model.embed_documents(chunks)

        self.collection.upsert(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        print(f"Stored {len(chunks)} chunks")

    # ------------------------------------------
    # Get existing document hash
    # ------------------------------------------

    def get_document_hash(
        self,
        document_id: str,
    ) -> str | None:
        
        results = self.collection.get(
            where={
                "document_id": document_id
            },
            include=["metadatas"]
        )

        metadatas = results.get("metadatas") or []

        if not metadatas:
            return None

        return metadatas[0].get("content_hash")

    # ------------------------------------------
    # Delete document and its chunks
    # ------------------------------------------

    def delete_document(
        self,
        document_id: str,
        legacy_url: str | None = None,
    ):
        # Delete chunks created by the new pipeline.
        self.collection.delete(
            where={
                "document_id": document_id
            }
        )

        # Also clean up chunks created by the old pipline,
        # which only stored the URL in their metadata.
        if legacy_url:
            self.collection.delete(
                where={
                    "url": legacy_url
                }
            )


    def search(
    self,
    query: str,
    top_k: int = 5,
    filters: dict | None = None,
    ) -> list[dict]:
        """
        Retrieve relevant chunks, optionally filtering by metadata.
        """

        if top_k <= 0:
            return []

        total_chunks = self.collection.count()

        if total_chunks == 0:
            return []

        query_embedding = self.embedding_model.embed_query(query)

        query_args = {
            "query_embeddings": [query_embedding],
            "n_results": min(top_k, total_chunks),
            "include": [
                "documents",
                "metadatas",
                "distances",
            ],
        }

        # Apply metadata filtering when provided.
        if filters:
            conditions = [
                {key: value}
                for key, value in filters.items()
                if value is not None
            ]

            if len(conditions) == 1:
                query_args["where"] = conditions[0]
            elif len(conditions) > 1:
                query_args["where"] = {"$and": conditions}

        results = self.collection.query(**query_args)

        retrieved = []

        documents = results.get("documents") or [[]]
        metadatas = results.get("metadatas") or [[]]
        distances = results.get("distances") or [[]]

        for index, document in enumerate(documents[0]):
            retrieved.append({
                "content": document,
                "metadata": metadatas[0][index],
                "distance": distances[0][index],
            })

        return retrieved

    # ------------------------------------------
    # Database statistics
    # ------------------------------------------
    
    def count(self) -> int:
        return self.collection.count()

