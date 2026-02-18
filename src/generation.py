import os
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
load_dotenv()

class Generation():
    def __init__(self, model: str = "gpt-4o", temperature: float = 0.1):
        self.model = model
        self.temperature = temperature
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("Provide OPENAI_API_KEY in environment variables.")
        self.llm = ChatOpenAI(model=self.model, temperature=self.temperature)   

    def generate_response(self, messages: list[dict]):
        try:
            response =  self.llm.invoke(messages)
            return response.content
        except Exception as e:
            print(f"Error generating response: {e}")
            return None
        
