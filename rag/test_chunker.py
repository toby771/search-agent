
from rag.chunker import chunk_text


def main():
    text = """
    Retrieval Augmented Generation (RAG) improves language models.

    A vector database stores document embeddings.
    These embeddings represent the semantic meaning of text.

    When a user asks a question, the system converts the query
    into an embedding and searches for relevant documents.

    The retrieved documents are then provided to the language model.
    This helps the model generate answers using external information.
    """

    chunks = chunk_text(
        text,
        chunk_size=150,
        overlap=30,
    )

    print("\n========== CHUNKING RESULTS ==========")

    for index, chunk in enumerate(chunks):
        print(f"\nChunk {index + 1}")
        print(f"Length: {len(chunk)}")
        print("-" * 40)
        print(chunk)

    # Basic validation
    assert len(chunks) > 0

    for chunk in chunks:
        assert len(chunk) <= 150

    # Empty input
    assert chunk_text("") == []

    # Invalid parameters
    try:
        chunk_text(text, chunk_size=100, overlap=100)
        raise AssertionError("Expected ValueError")
    except ValueError:
        pass

    print("\nAll chunking tests passed!")


if __name__ == "__main__":
    main()
