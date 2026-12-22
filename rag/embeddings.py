from sentence_transformers import SentenceTransformer

class EmbeddingModel:

    def __init__(
        self,
        model_name: str = "./models" # "sentence-transformers/all-MiniLM-L6-v2"
    ):
        print("Loading embedding model...")

        self.model = SentenceTransformer(model_name)

        print("Embedding model loaded.")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """
        Convert multiple documents into vectors.
        """

        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )

        return embeddings.tolist()


    def embed_query(self, query: str) -> list[float]:
        """
        Convert user query into vectors.
        """

        embedding = self.model.encode(
            query,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )

        return embedding.tolist()

