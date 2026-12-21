import os
from pathlib import Path
import json
from dotenv import load_dotenv
from openai import OpenAI
from app.services.tools import TOOLS, run_tool
load_dotenv()

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
BUSINESS_NAME = os.getenv("BUSINESS_NAME", "pakshop")
PROMPT_VERSION = os.getenv("PROMPT_VERSION", "v1")


def load_system_prompt():
    prompt_file = PROMPTS_DIR / f"{BUSINESS_NAME}_{PROMPT_VERSION}.txt"
    return prompt_file.read_text(encoding="utf-8")


SYSTEM_PROMPT = load_system_prompt()
MAX_TOOL_ROUNDS = 3

def generate_response(message, history=None, db=None):
    client = OpenAI()

    input_items = list(history or [])
    input_items.append({"role": "user", "content": message})

    for _ in range(MAX_TOOL_ROUNDS):
        response = client.responses.create(
            model=os.environ["OPENAI_MODEL"],
            instructions=SYSTEM_PROMPT,
            input=input_items,
            tools=TOOLS,
        )

        function_calls = [item for item in response.output if item.type == "function_call"]

        if not function_calls:
            return response.output_text

        input_items += response.output

        for call in function_calls:
            print(f"[TOOL CALL] {call.name}({call.arguments})")
            result = run_tool(call.name, call.arguments, db)
            print(f"[TOOL RESULT] {result}")

            input_items.append({
                "type": "function_call_output",
                "call_id": call.call_id,
                "output": json.dumps(result),
            })

    return "Sorry, I could not complete this request right now. Please try again shortly."

   