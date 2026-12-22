
from sentence_transformers import CrossEncoder


class Reranker:

    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
    ):
        print("Loading reranker model:", model_name)

        self.model = CrossEncoder(model_name)

        print("Reranker loaded.")

    def rerank(
        self,
        query: str,
        documents: list[dict],
    ) -> list[dict]:
        """
        Score and reorder retrieved documents.
        """

        if not documents:
            return []

        pairs = [
            (query, document["content"])
            for document in documents
        ]

        scores = self.model.predict(pairs)

        ranked_documents = []

        for document, score in zip(documents, scores):
            result = dict(document)
            result["rerank_score"] = float(score)

            ranked_documents.append(result)

        ranked_documents.sort(
            key=lambda item: item["rerank_score"],
            reverse=True,
        )

        return ranked_documents
