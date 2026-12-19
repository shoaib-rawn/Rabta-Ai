import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
BUSINESS_NAME = os.getenv("BUSINESS_NAME", "pakshop")
PROMPT_VERSION = os.getenv("PROMPT_VERSION", "v1")


def load_system_prompt():
    prompt_file = PROMPTS_DIR / f"{BUSINESS_NAME}_{PROMPT_VERSION}.txt"
    return prompt_file.read_text(encoding="utf-8")


SYSTEM_PROMPT = load_system_prompt()


def generate_response(message, history=None):
    client = OpenAI()

    messages = list(history or [])
    messages.append({
        "role": "user",
        "content": message
    })

    response = client.responses.create(
        model=os.environ["OPENAI_MODEL"],
        instructions=SYSTEM_PROMPT,
        input=messages
    )

    return response.output_text
