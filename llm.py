from dotenv import load_dotenv
import os
from langchain_mistralai import ChatMistralAI





load_dotenv()

MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")

if not MISTRAL_API_KEY:
    raise ValueError("MISTRAL_API_KEY is missing in .env file")



llm = ChatMistralAI(
    model="mistral-small-latest",
    temperature=0.2,
    api_key=MISTRAL_API_KEY,
)



def get_llm():
    """
    Returns configured LLM instance.
    Use this if you want to swap models later.
    """
    return llm
