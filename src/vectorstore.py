import faiss
from typing import List

from langchain_community.docstore.in_memory import InMemoryDocstore
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from .embeddings import Embeddings


class VectorStore(Embeddings):

    def __init__(
        self,
        model: str = "text-embedding-3-small",
        k: int =3,
        lambda_mult: float = 0.25,
    ):
        super().__init__(model)

        # 🔥 Detect embedding dimension dynamically
        # test_vector = self.embedder.embed_query("test")
        dimension = 1536 #len(test_vector)

        self.index = faiss.IndexFlatL2(dimension)

        self.vector_store = FAISS(
            embedding_function=self.embedder,
            index=self.index,
            docstore=InMemoryDocstore(),
            index_to_docstore_id={},
        )

        self.k = k
        self.lambda_mult = lambda_mult
        self.retriever = None

        print("Embedding dimension:", dimension)


    def add_documents(self, documents: List[Document]) -> None:
        """Add documents to the vector store."""
        if not documents:
            return
        self.vector_store.add_documents(documents)
        print("Index size:", self.index.ntotal)
        # Recreate retriever after adding documents
        self.retriever = self.vector_store.as_retriever(
            search_type="similarity",
            search_kwargs={
                "k": self.k,
                # "lambda_mult": self.lambda_mult,
            },
        )
        print(f"{len(documents)} documents are added")

    def search(self, query: str) -> List[Document]:
        """Search documents using MMR retrieval."""
        if not query.strip() or self.retriever is None:
            return []
        documents = self.retriever.invoke(query)
        print(f"{len(documents)} are retrieved")
        return documents

    # -----------------------------------------------------
    # Optional Persistence
    # -----------------------------------------------------

    def save(self, path: str) -> None:
        """Persist FAISS index to disk."""
        self.vector_store.save_local(path)

    @classmethod
    def load(
        cls,
        path: str,
        model: str = "text-embedding-3-small",
        dimensions: int = 1536,
        k: int = 6,
        lambda_mult: float = 0.25,
    ) -> "VectorStore":
        """Load FAISS index from disk."""
        instance = cls(model=model, dimensions=dimensions, k=k, lambda_mult=lambda_mult)
        instance.vector_store = FAISS.load_local(
            path,
            instance.embedder,
            allow_dangerous_deserialization=True,
        )
        instance.retriever = instance.vector_store.as_retriever(
            search_type="mmr",
            search_kwargs={
                "k": k,
                "lambda_mult": lambda_mult,
            },
        )
        return instance
    

    



