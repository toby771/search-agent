
import tempfile

from rag.pipeline import RAGPipeline


def main():
    with tempfile.TemporaryDirectory() as db_path:

        rag = RAGPipeline(
            db_path=db_path,
            collection_name="metadata_test",
        )

        rag.ingest_document(
            title="Python Research",
            url="https://example.com/python",
            content=(
                "Python is a programming language. "
                "Python supports machine learning and web development. "
            ) * 20,
        )

        rag.ingest_document(
            title="AI Research",
            url="https://example.com/ai",
            content=(
                "Artificial intelligence uses machine learning. "
                "Neural networks are important in modern AI systems. "
            ) * 20,
        )

        print("\n========== TEST 1: NO FILTER ==========")

        results = rag.retrieve(
            query="machine learning",
            top_k=10,
        )

        print("Results:", len(results))

        assert len(results) > 0

        print("\n========== TEST 2: FILTER BY URL ==========")

        results = rag.retrieve(
            query="machine learning",
            top_k=10,
            url="https://example.com/python",
        )

        print("Results:", len(results))

        for result in results:
            print(result["metadata"]["title"])

        assert len(results) > 0

        assert all(
            result["metadata"]["url"] ==
            "https://example.com/python"
            for result in results
        )

        print("\n========== TEST 3: FILTER BY TITLE ==========")

        results = rag.retrieve(
            query="machine learning",
            top_k=10,
            title="AI Research",
        )

        print("Results:", len(results))

        assert len(results) > 0

        assert all(
            result["metadata"]["title"] == "AI Research"
            for result in results
        )

        print("\nALL METADATA FILTER TESTS PASSED!")


if __name__ == "__main__":
    main()
