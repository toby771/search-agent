import hashlib

from rag.chunker import chunk_text
from rag.vector_store import VectorStore

class RAGPipeline:

    def __init__(self):

        self.vector_store = VectorStore()

    def ingest_document(
        self,
        title: str,
        url: str,
        content: str,
    ) -> int:
        """
        Process a webpage and save it in the vector database.
        """

        chunks = chunk_text(
            content,
            chunk_size=1000,
            overlap=200,
        )

        if not chunks:
            print("No content to ingest.")
            return 0

        ids = []
        metadatas = []

        for index, chunk in enumerate(chunks):

            raw_id = f"{url}:{index}"

            chunk_id = hashlib.sha256(
                raw_id.encode("utf-8")
            ).hexdigest()

            ids.append(chunk_id)

            metadatas.append({
                "title": title,
                "url": url,
                "chunk_index": index,
            })

        self.vector_store.add_documents(
            chunks=chunks,
            metadatas=metadatas,
            ids=ids,
        )

        return len(chunks)

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[dict]:
        """
        Retrieve the relevant knowledge for a question.
        """

        return self.vector_store.search(
            query=query,
            top_k=top_k
        )

    