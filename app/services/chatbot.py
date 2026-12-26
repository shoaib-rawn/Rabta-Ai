import json
import os
import re
import time
import traceback
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from app.services.tools import business_tools, run_tool

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL") or None,
)

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "openai/gpt-oss-20b")
REASONING_EFFORT = os.getenv("REASONING_EFFORT", "low")

BUSINESS_NAME = os.getenv("BUSINESS_NAME", "pakshop")
PROMPT_VERSION = os.getenv("PROMPT_VERSION", "v5")
PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

prompt_file = PROMPTS_DIR / f"{BUSINESS_NAME}_{PROMPT_VERSION}.txt"
if not prompt_file.exists():
    raise FileNotFoundError(f"Prompt file not found: {prompt_file}")
SYSTEM_PROMPT = prompt_file.read_text(encoding="utf-8")

# Do cheezon ka order: search, search, quote, jawab = 4 rounds. Thori gunjaish ke saath 5.
MAX_TOOL_ROUNDS = 5
FALLBACK_MESSAGE = (
    "Maazrat, abhi aap ke sawal ka jawab nahi ban saka. "
    "Thori der baad dobara koshish karein, ya dukaan se WhatsApp par baat kar lein."
)

URDU_SCRIPT_PATTERN = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")

ROMAN_URDU_WORDS = {
    "hai", "hain", "kya", "kyun", "kaise", "kab", "kahan", "kitna", "kitni", "kitne",
    "mera", "meri", "mere", "mujhe", "aap", "hum", "nahi", "nai", "karna", "karun",
    "karen", "raha", "rahi", "gaya", "gayi", "nikla", "chahiye", "wala", "wali",
    "liye", "bhi", "aur", "ayega", "milega", "sakta", "sakti",
    # Dukaan ke alfaaz (Nature's Fresh)
    "aadha", "adha", "pao", "paao", "wale", "milta", "milti",
    "shehad", "sarson", "tel", "chawal", "makhi", "chhoti", "choti",
    # Spelling ki shaklein, aur tasdeeq
    "chiye", "chaiye", "chahye", "chahie", "haan", "jee",
    # Order ka haal
    "raste", "rastay", "pohncha", "poncha", "pahuncha", "pohnchi", "mein",
}


def looks_like_roman_urdu(message):
    words = re.findall(r"[a-zA-Z]+", message.lower())
    return any(word in ROMAN_URDU_WORDS for word in words)


SHORT_MESSAGE_WORDS = 3

LANGUAGE_INSTRUCTIONS = {
    "urdu_script": "The customer wrote in Urdu script. Reply in Urdu script.",
    "roman_urdu": (
        "The customer wrote in Roman Urdu (Urdu using English letters). "
        "Reply in Roman Urdu using English letters. "
        "Do not reply in English and do not use Urdu script."
    ),
    # Shak ki haalat: narm hidayat, taa ke AI ghalat andaze par majboor na ho
    "english": (
        "The customer seems to write in English. Reply in English using English letters only, "
        "unless the message is clearly Roman Urdu (Urdu written in English letters, often with "
        "spellings like 'he', 'main', 'chiye'); then reply in Roman Urdu."
    ),
}


def detect_language(text):
    if URDU_SCRIPT_PATTERN.search(text):
        return "urdu_script"
    if looks_like_roman_urdu(text):
        return "roman_urdu"
    return "english"


def conversation_language(message, history=None):
    language = detect_language(message)
    if language != "english":
        return language

    # Lamba English message waqai English hai
    if len(re.findall(r"[a-zA-Z]+", message)) > SHORT_MESSAGE_WORDS:
        return "english"

    # Chhota ya ghair wazeh message: pichle sawalon ki zubaan lo
    for item in reversed(history or []):
        if item.get("role") == "user":
            previous = detect_language(item["content"])
            if previous != "english":
                return previous

    return "english"


def script_instruction(message, history=None):
    return LANGUAGE_INSTRUCTIONS[conversation_language(message, history)]


def model_options():
    """Settings shared by every LLM call. Reasoning effort can be turned off from .env."""
    options = {"model": OPENAI_MODEL}
    if REASONING_EFFORT:
        options["reasoning"] = {"effort": REASONING_EFFORT}
    return options


def ensure_script(client, message, answer):
    customer_used_urdu_script = bool(URDU_SCRIPT_PATTERN.search(message))
    answer_has_urdu_script = bool(URDU_SCRIPT_PATTERN.search(answer))

    if customer_used_urdu_script or not answer_has_urdu_script:
        return answer

    print("[SCRIPT FIX] Rewriting reply in Roman Urdu")
    started = time.perf_counter()
    response = client.responses.create(
        **model_options(),
        instructions=(
            "Rewrite the text in Roman Urdu using only English letters. "
            "Keep the meaning, numbers and order IDs exactly the same. "
            "Return only the rewritten text."
        ),
        input=answer,
    )
    print(f"[LLM] script fix: {time.perf_counter() - started:.1f}s")
    return response.output_text


def generate_response(message, history=None, db=None, context=None):
    input_items = list(history or [])
    input_items.append({"role": "user", "content": message})
    instructions = f"{SYSTEM_PROMPT}\n\n{script_instruction(message, history)}"
    tools = business_tools()

    try:
        for round_number in range(MAX_TOOL_ROUNDS):
            started = time.perf_counter()
            response = client.responses.create(
                **model_options(),
                instructions=instructions,
                input=input_items,
                tools=tools,
            )
            usage = response.usage
            print(
                f"[LLM] round {round_number + 1}: {time.perf_counter() - started:.1f}s, "
                f"tokens={usage.total_tokens if usage else 'n/a'}"
            )

            function_calls = [item for item in response.output if item.type == "function_call"]

            if not function_calls:
                return ensure_script(client, message, response.output_text)

            input_items += response.output

            for call in function_calls:
                print(f"[TOOL CALL] {call.name}({call.arguments})")
                result = run_tool(call.name, call.arguments, db, context)
                print(f"[TOOL RESULT] {result}")
                input_items.append({
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": json.dumps(result),
                })

        print(f"[LLM] stopped after {MAX_TOOL_ROUNDS} tool rounds")
        return FALLBACK_MESSAGE

    except Exception:
        # AI ki service fail (tool ki ghalti, 429, net): customer ko shaistagi se jawab, tafseel log mein
        print("[LLM ERROR] The model call failed:")
        traceback.print_exc()
        return FALLBACK_MESSAGE
