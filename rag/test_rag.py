
from rag.pipeline import RAGPipeline


def main():

    rag = RAGPipeline()

    # Example document to store.
    title = "Introduction to RAG"

    url = "https://example.com/rag-introduction"

    content = """
    Retrieval-Augmented Generation is an AI architecture.

    RAG combines information retrieval with language generation.

    A vector database stores embeddings of document chunks.

    When a user asks a question, the system converts the
    question into an embedding and searches for similar
    document chunks.

    The retrieved information is passed to a language model
    to help generate an accurate answer.

    ChromaDB is an example of a vector database.
    """

    # 1. Ingest document.
    print("\nIngesting document...")

    count = rag.ingest_document(
        title=title,
        url=url,
        content=content,
    )

    print("Chunks created:", count)

    # 2. Retrieve relevant information.
    query = "How does a vector database help RAG?"

    print("\nSearching:", query)

    results = rag.retrieve(
        query=query,
        top_k=3,
    )

    # 3. Display results.
    print("\nRetrieved documents:")

    for index, result in enumerate(results, start=1):

        print(f"\nResult {index}")

        print("Content:", result["content"])

        print("Source:", result["metadata"]["url"])

        print("Distance:", result["distance"])

    print("\nTotal stored chunks:", rag.vector_store.count())


if __name__ == "__main__":
    main()
