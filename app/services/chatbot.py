import json
import os
import re
import time
import traceback
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI, RateLimitError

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

# Jab AI KHAALI jawab de: har zubaan mein ek saaf, shaistagi ka paigham
EMPTY_REPLY_MESSAGES = {
    "roman_urdu": (
        "Maazrat, main sirf Nature's Fresh ke products, orders aur dukaan se jure "
        "sawalon mein madad kar sakta hoon."
    ),
    "urdu_script": "معذرت، میں صرف نیچرز فریش کی مصنوعات، آرڈرز اور دکان سے متعلق سوالات میں مدد کر سکتا ہوں۔",
    "english": "Sorry, I can only help with Nature's Fresh products, orders and store questions.",
}

# Jab AI service ki had (rate limit) khatam ho: customer ko sach batao
BUSY_MESSAGES = {
    "roman_urdu": (
        "Maazrat, abhi bohat zyada sawal aa rahe hain. Thori der baad dobara koshish karein, "
        "ya upar 'Chat on WhatsApp' button se dukaan se baat kar lein."
    ),
    "urdu_script": (
        "معذرت، اس وقت بہت زیادہ سوالات آ رہے ہیں۔ تھوڑی دیر بعد دوبارہ کوشش کریں، "
        "یا اوپر واٹس ایپ کے بٹن سے دکان سے بات کر لیں۔"
    ),
    "english": (
        "Sorry, we are getting a lot of questions right now. Please try again in a little while, "
        "or use the 'Chat on WhatsApp' button at the top to talk to the store."
    ),
}

# Rewrite wale AI ki "andar ki baatein", jo kabhi customer tak nahi jani chahiyein
REWRITE_META_PHRASES = ("rewrite", "provide the content", "no text", "the text you", "converted to")

URDU_SCRIPT_PATTERN = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
LATIN_LETTER_PATTERN = re.compile(r"[a-zA-Z]")

# Aadhe se zyada harf Urdu ke hon, tab hi Urdu script (EK harf kaafi nahi)
URDU_SCRIPT_SHARE = 0.5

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
    # Sawal aur madad
    "batao", "bataen", "bataiye", "kia", "sakte", "sakty", "karsakte", "karsakty",
    # Chhote, aam alfaaz jo English mein taqreeban kabhi nahi aate
    "kar", "karo", "karein", "kardo", "ga", "gi", "ge", "tum", "tume", "tumhe",
    "kl", "kal", "pata", "ap", "apko", "aapko", "hy", "hoon", "hun", "theek", "thik",
    # Aur shaklein
    "jayen", "jyen", "jaye", "jaenge", "jayenge", "milenge", "hote", "hoty", "hoti",
    "wese", "waise", "waisay",
}

# Jawab English mein hai, is ki pehchaan (Roman Urdu mein ye taqreeban nahi aate)
ENGLISH_MARKERS = {
    "the", "you", "your", "please", "is", "are", "to", "and", "for",
    "we", "our", "will", "have", "sorry", "would", "like", "this", "that",
}

# Hindi ke alfaaz jo model kabhi kabhi Roman Urdu mein mila deta hai
HINDI_TO_URDU = {
    "kripya": "meharbani se",
    "kripaya": "meharbani se",
    "dhanyavaad": "shukriya",
    "dhanyavad": "shukriya",
    "dhanyawad": "shukriya",
    "sahayata": "madad",
    "samasya": "masla",
    "prashn": "sawal",
    "prashna": "sawal",
    "uttar": "jawab",
    "pratiksha": "intezar",
    "sampark": "rabta",
    "upyog": "istemal",
    "suvidha": "sahulat",
    "avashyak": "zaroori",
}
HINDI_WORD_PATTERN = re.compile(r"\b(" + "|".join(HINDI_TO_URDU) + r")\b", re.IGNORECASE)


def urdu_script_share(text):
    urdu = len(URDU_SCRIPT_PATTERN.findall(text))
    latin = len(LATIN_LETTER_PATTERN.findall(text))
    total = urdu + latin
    return urdu / total if total else 0.0


def looks_like_roman_urdu(message):
    words = re.findall(r"[a-zA-Z]+", message.lower())
    return any(word in ROMAN_URDU_WORDS for word in words)


SHORT_MESSAGE_WORDS = 3

LANGUAGE_INSTRUCTIONS = {
    "urdu_script": "The customer wrote in Urdu script. Reply in Urdu script.",
    "roman_urdu": (
        "The customer wrote in Roman Urdu (Urdu using English letters). "
        "Reply in Roman Urdu using English letters, with Urdu words, not Hindi words. "
        "Do not reply in English and do not use Urdu script."
    ),
    # Shak ki haalat: narm hidayat, taa ke AI ghalat andaze par majboor na ho
    "english": (
        "The customer seems to write in English. Reply in English using English letters only, "
        "unless the message is clearly Roman Urdu (Urdu written in English letters, often with "
        "spellings like 'he', 'main', 'chiye', 'pass'); then reply in Roman Urdu. "
        "Use ONE language for the whole reply, including any notes."
    ),
}


def detect_language(text):
    if urdu_script_share(text) >= URDU_SCRIPT_SHARE:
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


def needs_roman_urdu_rewrite(message, answer, history=None):
    """Customer ne (pakka) Roman Urdu likha, lekin AI ne English mein jawab diya?"""
    if conversation_language(message, history) != "roman_urdu":
        return False
    words = re.findall(r"[a-zA-Z]+", answer.lower())
    roman = sum(1 for word in words if word in ROMAN_URDU_WORDS)
    english = sum(1 for word in words if word in ENGLISH_MARKERS)
    return roman == 0 and english >= 2


def replace_hindi_words(text):
    """Hindi ke alfaaz ko Urdu mein badlo, bina kisi AI call ke."""
    def swap(match):
        word = match.group(0)
        urdu = HINDI_TO_URDU[word.lower()]
        return urdu[0].upper() + urdu[1:] if word[0].isupper() else urdu

    fixed = HINDI_WORD_PATTERN.sub(swap, text)
    if fixed != text:
        print("[LANGUAGE FIX] Replaced Hindi words with Urdu words")
    return fixed


def safe_rewrite_result(original, rewritten):
    """Rewrite wale AI ka nateeja bhi untrusted hai: khaali ya ajeeb ho to asli jawab rakho."""
    cleaned = (rewritten or "").strip()
    if not cleaned:
        return original

    lowered = cleaned.lower()
    original_lowered = original.lower()
    if any(phrase in lowered and phrase not in original_lowered for phrase in REWRITE_META_PHRASES):
        print("[LANGUAGE FIX] Rewrite looked wrong, keeping the original reply")
        return original
    return cleaned


def model_options():
    """Settings shared by every LLM call. Reasoning effort can be turned off from .env."""
    options = {"model": OPENAI_MODEL}
    if REASONING_EFFORT:
        options["reasoning"] = {"effort": REASONING_EFFORT}
    return options


def rewrite_in_roman_urdu(client, answer, reason):
    print(f"[LANGUAGE FIX] {reason}: rewriting reply in Roman Urdu")
    started = time.perf_counter()
    try:
        response = client.responses.create(
            **model_options(),
            instructions=(
                "You will receive a shop assistant's reply between <reply> tags. "
                "Rewrite it in Roman Urdu using only English letters and Urdu words, not Hindi words. "
                "Keep the meaning, numbers, prices, sizes, product names and order IDs exactly the same. "
                "Keep any bullet lists or tables. Return only the rewritten reply, without the tags."
            ),
            input=f"<reply>\n{answer}\n</reply>",
        )
    except RateLimitError:
        # Had khatam: zubaan ki safai chhor do, asli jawab hi bhej do
        print("[LANGUAGE FIX] Skipped: rate limit reached")
        return answer
    print(f"[LLM] language fix: {time.perf_counter() - started:.1f}s")
    return safe_rewrite_result(answer, response.output_text)


def ensure_language(client, message, answer, history=None):
    customer_used_urdu_script = urdu_script_share(message) >= URDU_SCRIPT_SHARE

    # Customer ne English harf likhe, lekin jawab Urdu script mein aaya (Day 3)
    if not customer_used_urdu_script and URDU_SCRIPT_PATTERN.search(answer):
        answer = rewrite_in_roman_urdu(client, answer, "Urdu script in a Latin-script chat")

    # Customer ne Roman Urdu likha, lekin AI ne English mein jawab diya (Day 8)
    elif needs_roman_urdu_rewrite(message, answer, history):
        answer = rewrite_in_roman_urdu(client, answer, "English reply to a Roman Urdu message")

    # Aakhri safai: Hindi ke alfaaz Urdu mein (Day 8)
    return replace_hindi_words(answer)


def generate_response(message, history=None, db=None, context=None):
    input_items = list(history or [])
    input_items.append({"role": "user", "content": message})
    language = conversation_language(message, history)
    instructions = f"{SYSTEM_PROMPT}\n\n{LANGUAGE_INSTRUCTIONS[language]}"
    tools = business_tools()
    print(f"[LANG] {language}")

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
                print(f"[LLM] requests for this message: {round_number + 1}")
                answer = (response.output_text or "").strip()
                if not answer:
                    # Khaali jawab ko kabhi rewrite na bhejo: seedha saaf paigham
                    print("[LLM] empty reply from the model")
                    return EMPTY_REPLY_MESSAGES[language]
                return ensure_language(client, message, answer, history)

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

    except RateLimitError as error:
        # Had khatam (requests ya tokens): customer ko sach batao, aur log mein poori tafseel
        print(f"[LLM RATE LIMIT] {error}")
        return BUSY_MESSAGES[language]

    except Exception:
        # AI ki service fail (tool ki ghalti, net): customer ko shaistagi se jawab, tafseel log mein
        print("[LLM ERROR] The model call failed:")
        traceback.print_exc()
        return FALLBACK_MESSAGE
