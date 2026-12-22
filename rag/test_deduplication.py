
import tempfile

from rag.pipeline import RAGPipeline


def main():

    # Use an isolated temporary database.
    with tempfile.TemporaryDirectory() as db_path:

        rag = RAGPipeline(
            db_path=db_path,
            collection_name="dedup_test",
        )

        title = "RAG Deduplication Test"
        url = "https://example.com/rag-test"

        # ----------------------------------
        # Test 1: First ingestion
        # ----------------------------------

        content = (
            "Retrieval augmented generation combines "
            "information retrieval with language generation. "
            "ChromaDB stores document embeddings. "
        ) * 100

        print("\n========== TEST 1 ==========")

        count1 = rag.ingest_document(
            title=title,
            url=url,
            content=content,
        )

        print("Chunks created:", count1)
        print("Database count:", rag.vector_store.count())

        assert count1 > 0

        first_count = rag.vector_store.count()

        # ----------------------------------
        # Test 2: Duplicate ingestion
        # ----------------------------------

        print("\n========== TEST 2 ==========")

        count2 = rag.ingest_document(
            title=title,
            url=url,
            content=content,
        )

        print("Chunks created:", count2)
        print("Database count:", rag.vector_store.count())

        assert count2 == 0
        assert rag.vector_store.count() == first_count

        print("PASS: Duplicate document skipped.")

        # ----------------------------------
        # Test 3: Updated document
        # ----------------------------------

        print("\n========== TEST 3 ==========")

        updated_content = (
            "Updated RAG documentation. "
            "The document now contains new information."
        )

        count3 = rag.ingest_document(
            title=title,
            url=url,
            content=updated_content,
        )

        print("Chunks created:", count3)
        print("Database count:", rag.vector_store.count())

        assert count3 > 0
        assert rag.vector_store.count() == count3

        print("PASS: Old chunks replaced.")

        # ----------------------------------
        # Test 4: Different URL
        # ----------------------------------

        print("\n========== TEST 4 ==========")

        count4 = rag.ingest_document(
            title="Another RAG Document",
            url="https://example.com/another-rag",
            content=updated_content,
        )

        print("Chunks created:", count4)
        print("Database count:", rag.vector_store.count())

        assert count4 > 0
        assert rag.vector_store.count() == count3 + count4

        print("PASS: Separate document stored.")

        print("\nALL DEDUPLICATION TESTS PASSED!")


if __name__ == "__main__":
    main()
