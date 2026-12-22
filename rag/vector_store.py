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

    def search(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[dict]:
        """
        Retrieve the most relevant document chunks.
        """

        query_embedding = self.embedding_model.embed_query(query)

        results = self.collection.query(
            query_embeddings = [query_embedding],
            n_results = top_k,
            include=[
                "documents",
                "metadatas",
                "distances",
            ], 
        )

        retrieved = []

        if not results["documents"]:
            return retrieved

        for i, document in enumerate(results["documents"][0]):

            retrieved.append({
                "content": document,
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i],            
            })

        return retrieved

    def count(self) -> int:
        return self.collection.count()