import os

from crewai import LLM
from dotenv import load_dotenv

load_dotenv()


def get_crew_llm():
    model = os.environ["OPENAI_MODEL"]
    return LLM(
        model=f"openai/{model}",
        base_url=os.getenv("OPENAI_BASE_URL"),
        api_key=os.environ["OPENAI_API_KEY"],
        temperature=0.2,
    )
