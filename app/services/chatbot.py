import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from app.services.tools import TOOLS, run_tool

load_dotenv()

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
BUSINESS_NAME = os.getenv("BUSINESS_NAME", "pakshop")
PROMPT_VERSION = os.getenv("PROMPT_VERSION", "v1")

MAX_TOOL_ROUNDS = 3

URDU_SCRIPT_PATTERN = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")


def load_system_prompt():
    prompt_file = PROMPTS_DIR / f"{BUSINESS_NAME}_{PROMPT_VERSION}.txt"
    return prompt_file.read_text(encoding="utf-8")


SYSTEM_PROMPT = load_system_prompt()


def script_instruction(message):
    if URDU_SCRIPT_PATTERN.search(message):
        return "The customer wrote in Urdu script. Reply in Urdu script."
    return (
        "The customer wrote using English (Latin) letters. "
        "Reply ONLY using English letters. If the message is Roman Urdu, reply in Roman Urdu. "
        "Never use Urdu script in this reply."
    )


def ensure_script(client, message, answer):
    customer_used_urdu_script = URDU_SCRIPT_PATTERN.search(message)
    answer_has_urdu_script = URDU_SCRIPT_PATTERN.search(answer)

    if customer_used_urdu_script or not answer_has_urdu_script:
        return answer

    print("[SCRIPT FIX] Urdu script in reply to a Latin-script message. Rewriting...")

    rewrite = client.responses.create(
        model=os.environ["OPENAI_MODEL"],
        instructions=(
            "Rewrite the text in Roman Urdu using only English (Latin) letters. "
            "Keep the meaning, facts, numbers and order IDs exactly the same. "
            "Return only the rewritten text."
        ),
        input=answer,
    )
    return rewrite.output_text


def generate_response(message, history=None, db=None):
    client = OpenAI()

    input_items = list(history or [])
    input_items.append({"role": "user", "content": message})

    instructions = SYSTEM_PROMPT + "\n\n" + script_instruction(message)

    for _ in range(MAX_TOOL_ROUNDS):
        response = client.responses.create(
            model=os.environ["OPENAI_MODEL"],
            instructions=instructions,
            input=input_items,
            tools=TOOLS,
        )

        function_calls = [item for item in response.output if item.type == "function_call"]

        if not function_calls:
            return ensure_script(client, message, response.output_text)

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
