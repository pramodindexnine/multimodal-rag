import os
from langchain_openai import OpenAIEmbeddings
from dotenv import load_dotenv

load_dotenv()


class Embeddings():
    def __init__(self, model: str = "text-embedding-3-small"):
        self.model = model

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("Provide OPENAI_API_KEY in environment variables.")

        self.embedder = OpenAIEmbeddings(model=self.model)

    
    def embed(self, text: str):
        return self.embedder.embed(text)
    
    def embed_documents(self, documents: list[str]):
        return self.embedder.embed_documents(documents)


