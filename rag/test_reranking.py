
import tempfile

from rag.pipeline import RAGPipeline


def main():

    with tempfile.TemporaryDirectory() as db_path:

        rag = RAGPipeline(
            db_path=db_path,
            collection_name="reranking_test",
            enable_reranking=True,
        )

        documents = [
            {
                "title": "Python Programming",
                "url": "https://example.com/python",
                "content": (
                    "Python is a programming language. "
                    "It is widely used for software development."
                ),
            },
            {
                "title": "Machine Learning",
                "url": "https://example.com/ml",
                "content": (
                    "Machine learning allows computers to learn "
                    "patterns from data. It uses algorithms and models."
                ),
            },
            {
                "title": "RAG Systems",
                "url": "https://example.com/rag",
                "content": (
                    "Retrieval augmented generation combines "
                    "document retrieval with language models. "
                    "Relevant documents are retrieved and passed "
                    "to a language model to generate an answer."
                ),
            },
        ]

        for document in documents:
            rag.ingest_document(
                title=document["title"],
                url=document["url"],
                content=document["content"],
            )

        query = (
            "How does retrieval augmented generation "
            "use retrieved documents?"
        )

        print("\n========== VECTOR RETRIEVAL ==========")

        vector_results = rag.vector_store.search(
            query=query,
            top_k=10,
        )

        for index, result in enumerate(vector_results):
            print(f"\n{index + 1}. {result['metadata']['title']}")
            print("Distance:", result["distance"])

        print("\n========== RERANKED RETRIEVAL ==========")

        ranked_results = rag.retrieve(
            query=query,
            top_k=5,
            candidate_k=10,
            max_distance=None,
        )

        for index, result in enumerate(ranked_results):
            print(f"\n{index + 1}. {result['metadata']['title']}")
            print("Rerank score:", result["rerank_score"])
            print("Distance:", result["distance"])

        assert len(ranked_results) > 0

        assert all(
            "rerank_score" in result
            for result in ranked_results
        )

        print("\nRERANKING TEST PASSED!")


if __name__ == "__main__":
    main()
