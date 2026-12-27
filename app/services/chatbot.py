import json
import os
import re
import time
import traceback
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI, RateLimitError

from app.services.business import current_business
from app.services.tools import business_tools, run_tool

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL") or None,
    max_retries=1,
)

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "openai/gpt-oss-20b")
REASONING_EFFORT = os.getenv("REASONING_EFFORT", "low")
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "")
COOLDOWN_SECONDS = 60
primary_blocked_until = 0.0

BUSINESS_NAME = os.getenv("BUSINESS_NAME", "pakshop")
PROMPT_VERSION = os.getenv("PROMPT_VERSION", "v5")
PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

prompt_file = PROMPTS_DIR / f"{BUSINESS_NAME}_{PROMPT_VERSION}.txt"
if not prompt_file.exists():
    raise FileNotFoundError(f"Prompt file not found: {prompt_file}")
SYSTEM_PROMPT = prompt_file.read_text(encoding="utf-8")

MAX_TOOL_ROUNDS = 5


# ---------- Tayyar messages (bina AI ke) ----------

FALLBACK_MESSAGE = (
    "Maazrat, abhi aap ke sawal ka jawab nahi ban saka. "
    "Thori der baad dobara koshish karein, ya dukaan se WhatsApp par baat kar lein."
)

EMPTY_REPLY_MESSAGES = {
    "roman_urdu": (
        "Maazrat, main sirf Nature's Fresh ke products, orders aur dukaan se jure "
        "sawalon mein madad kar sakta hoon."
    ),
    "urdu_script": "معذرت، میں صرف نیچرز فریش کی مصنوعات، آرڈرز اور دکان سے متعلق سوالات میں مدد کر سکتا ہوں۔",
    "english": "Sorry, I can only help with Nature's Fresh products, orders and store questions.",
}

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

ORDER_PLACED_MESSAGES = {
    "english": (
        "Your order has been placed! 🎉\n\n- Order ID: {id}\n- Total: Rs {total}\n\n"
        "The store will review it. To check the status, ask me here with the order ID."
    ),
    "roman_urdu": (
        "Aap ka order ho gaya! 🎉\n\n- Order ID: {id}\n- Total: Rs {total}\n\n"
        "Ab dukaan isay dekhegi. Status ke liye yahin order ID ke saath poochh lein."
    ),
    "urdu_script": (
        "آپ کا آرڈر ہو گیا! 🎉\n\n- آرڈر آئی ڈی: {id}\n- کل رقم: {total} روپے\n\n"
        "اب دکان اسے دیکھے گی۔ اسٹیٹس کے لیے یہیں آرڈر آئی ڈی کے ساتھ پوچھ لیں۔"
    ),
}
DELIVERY_PENDING = {
    "english": "\n\nDelivery is not in this total. The store will confirm it on WhatsApp.",
    "roman_urdu": "\n\nIs total mein delivery shamil nahi. Wo dukaan WhatsApp par batayegi.",
    "urdu_script": "\n\nاس رقم میں ڈیلیوری شامل نہیں۔ وہ دکان واٹس ایپ پر بتائے گی۔",
}

# "ok", "ji", "haan" yahan NAHI: wo order ki tasdeeq ho sakte hain
SMALL_TALK = {
    "greeting": {
        "hi", "hello", "hlo", "helo", "hey", "salam", "aoa", "assalamualaikum",
        "assalam o alaikum", "asalam o alaikum", "السلام علیکم", "سلام",
    },
    "thanks": {"thanks", "thank you", "shukriya", "شکریہ"},
    "bye": {"bye", "allah hafiz", "khuda hafiz", "اللہ حافظ", "خدا حافظ"},
}
ROMAN_SMALL_TALK = {
    "salam", "aoa", "assalamualaikum", "assalam o alaikum", "asalam o alaikum",
    "shukriya", "allah hafiz", "khuda hafiz",
}
QUICK_REPLIES = {
    "greeting": {
        "english": "Hello! Welcome to {store}. How can I help you?",
        "roman_urdu": "Assalam-o-Alaikum! {store} mein khush aamdeed. Main kya madad kar sakta hoon?",
        "urdu_script": "السلام علیکم! {store} میں خوش آمدید۔ میں کیا مدد کر سکتا ہوں؟",
    },
    "thanks": {
        "english": "You're welcome!",
        "roman_urdu": "Khushi hui! Aur kuch chahiye ho to zaroor batayein.",
        "urdu_script": "خوشی ہوئی! اور کچھ چاہیے ہو تو ضرور بتائیں۔",
    },
    "bye": {
        "english": "Goodbye! Have a great day.",
        "roman_urdu": "Allah Hafiz! Apna khayal rakhein.",
        "urdu_script": "اللہ حافظ! اپنا خیال رکھیں۔",
    },
}


# ---------- Zubaan ki pehchaan ----------

URDU_SCRIPT_PATTERN = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
LATIN_LETTER_PATTERN = re.compile(r"[a-zA-Z]")
URDU_SCRIPT_SHARE = 0.5
SHORT_MESSAGE_WORDS = 3

ROMAN_URDU_WORDS = {
    "hai", "hain", "kya", "kyun", "kaise", "kab", "kahan", "kitna", "kitni", "kitne",
    "mera", "meri", "mere", "mujhe", "aap", "hum", "nahi", "nai", "karna", "karun",
    "karen", "raha", "rahi", "gaya", "gayi", "nikla", "chahiye", "wala", "wali",
    "liye", "bhi", "aur", "ayega", "milega", "sakta", "sakti",
    "aadha", "adha", "pao", "paao", "wale", "milta", "milti",
    "shehad", "sarson", "tel", "chawal", "makhi", "chhoti", "choti",
    "chiye", "chaiye", "chahye", "chahie", "haan", "jee",
    "raste", "rastay", "pohncha", "poncha", "pahuncha", "pohnchi", "mein",
    "batao", "bataen", "bataiye", "kia", "sakte", "sakty", "karsakte", "karsakty",
    "kar", "karo", "karein", "kardo", "ga", "gi", "ge", "tum", "tume", "tumhe",
    "kl", "kal", "pata", "ap", "apko", "aapko", "hy", "hoon", "hun", "theek", "thik",
    "jayen", "jyen", "jaye", "jaenge", "jayenge", "milenge", "hote", "hoty", "hoti",
    "wese", "waise", "waisay",
}

ENGLISH_MARKERS = {
    "the", "you", "your", "please", "is", "are", "to", "and", "for",
    "we", "our", "will", "have", "sorry", "would", "like", "this", "that",
    "what", "how", "which", "where", "can", "want", "need", "my", "i",
}

LANGUAGE_INSTRUCTIONS = {
    "urdu_script": "The customer wrote in Urdu script. Reply in Urdu script.",
    "roman_urdu": (
        "The customer wrote in Roman Urdu (Urdu using English letters). "
        "Reply in Roman Urdu using English letters, with Urdu words, not Hindi words. "
        "Do not reply in English and do not use Urdu script."
    ),
    "english": (
        "The customer seems to write in English. Reply in English using English letters only, "
        "unless the message is clearly Roman Urdu (Urdu written in English letters, often with "
        "spellings like 'he', 'main', 'chiye', 'pass'); then reply in Roman Urdu. "
        "Use ONE language for the whole reply, including any notes."
    ),
}


def urdu_script_share(text):
    urdu = len(URDU_SCRIPT_PATTERN.findall(text))
    latin = len(LATIN_LETTER_PATTERN.findall(text))
    total = urdu + latin
    return urdu / total if total else 0.0


def looks_like_roman_urdu(message):
    words = re.findall(r"[a-zA-Z]+", message.lower())
    # "250 ml do": aakhri "do" = de do
    if words and words[-1] == "do" and "you" not in words:
        return True
    return any(word in ROMAN_URDU_WORDS for word in words)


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

    # Naam aur pata kisi zubaan ka saboot nahi: English tab, jab English alfaaz hon
    words = re.findall(r"[a-zA-Z]+", message.lower())
    if len(words) > SHORT_MESSAGE_WORDS and ENGLISH_MARKERS & set(words):
        return "english"

    for item in reversed(history or []):
        if item.get("role") == "user":
            previous = detect_language(item["content"])
            if previous != "english":
                return previous
    return "english"


def script_instruction(message, history=None):
    return LANGUAGE_INSTRUCTIONS[conversation_language(message, history)]


# ---------- Model ki calls ----------

def model_options(model=None):
    """Settings shared by every LLM call."""
    options = {"model": model or OPENAI_MODEL}
    if REASONING_EFFORT:
        options["reasoning"] = {"effort": REASONING_EFFORT}
    return options


def send_request(purpose, model, options):
    raw = client.responses.with_raw_response.create(**model_options(model), **options)
    left = raw.headers.get("x-ratelimit-remaining-requests", "n/a")
    print(f"[LLM REQUEST] {purpose}, model={model}, left today={left}")
    return raw.parse()


def create_response(purpose, **options):
    """Main model; had khatam ho to backup model."""
    global primary_blocked_until
    if not FALLBACK_MODEL or time.monotonic() >= primary_blocked_until:
        try:
            return send_request(purpose, OPENAI_MODEL, options)
        except RateLimitError as error:
            if not FALLBACK_MODEL:
                raise
            print(f"[LLM RATE LIMIT] switching to {FALLBACK_MODEL}: {error}")
            primary_blocked_until = time.monotonic() + COOLDOWN_SECONDS
    return send_request(purpose, FALLBACK_MODEL, options)


# ---------- Jawab ki jaanch aur safai ----------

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
REWRITE_META_PHRASES = ("rewrite", "provide the content", "no text", "the text you", "converted to")


def needs_roman_urdu_rewrite(message, answer, history=None):
    """Customer ne Roman Urdu likha, lekin AI ne English mein jawab diya?"""
    if conversation_language(message, history) != "roman_urdu":
        return False
    words = re.findall(r"[a-zA-Z]+", answer.lower())
    roman = sum(1 for word in words if word in ROMAN_URDU_WORDS)
    english = sum(1 for word in words if word in ENGLISH_MARKERS)
    return english >= 2 and english > roman * 2


def replace_hindi_words(text):
    def swap(match):
        word = match.group(0)
        urdu = HINDI_TO_URDU[word.lower()]
        return urdu[0].upper() + urdu[1:] if word[0].isupper() else urdu

    fixed = HINDI_WORD_PATTERN.sub(swap, text)
    if fixed != text:
        print("[LANGUAGE FIX] Replaced Hindi words with Urdu words")
    return fixed


def safe_rewrite_result(original, rewritten):
    """Rewrite wale AI ka nateeja bhi untrusted hai."""
    cleaned = (rewritten or "").strip()
    if not cleaned:
        return original
    lowered, original_lowered = cleaned.lower(), original.lower()
    if any(phrase in lowered and phrase not in original_lowered for phrase in REWRITE_META_PHRASES):
        print("[LANGUAGE FIX] Rewrite looked wrong, keeping the original reply")
        return original
    return cleaned


def rewrite_in_roman_urdu(answer, reason):
    print(f"[LANGUAGE FIX] {reason}: rewriting reply in Roman Urdu")
    try:
        response = create_response(
            "language fix",
            instructions=(
                "You will receive a shop assistant's reply between <reply> tags. "
                "Rewrite it in Roman Urdu using only English letters and Urdu words, not Hindi words. "
                "Keep the meaning, numbers, prices, sizes, product names and order IDs exactly the same. "
                "Keep any bullet lists or tables. Return only the rewritten reply, without the tags."
            ),
            input=f"<reply>\n{answer}\n</reply>",
        )
    except RateLimitError:
        print("[LANGUAGE FIX] Skipped: rate limit reached")
        return answer
    return safe_rewrite_result(answer, response.output_text)


def localize_price_note(answer, language):
    """Tool ka English note customer ki zubaan mein, bina AI call ke."""
    business = current_business()
    note = business.get("price_note")
    translated = business.get("price_note_translations", {}).get(language)
    if note and translated:
        return answer.replace(note, translated)
    return answer


def ensure_language(message, answer, history=None):
    customer_used_urdu_script = urdu_script_share(message) >= URDU_SCRIPT_SHARE

    if not customer_used_urdu_script and URDU_SCRIPT_PATTERN.search(answer):
        answer = rewrite_in_roman_urdu(answer, "Urdu script in a Latin-script chat")
    elif needs_roman_urdu_rewrite(message, answer, history):
        answer = rewrite_in_roman_urdu(answer, "English reply to a Roman Urdu message")

    answer = localize_price_note(answer, conversation_language(message, history))
    # Khaas dash ko aam dash banao, warna receipt ka button nahi aata
    answer = re.sub("[\u2010\u2011]", "-", answer)
        # ₹ India ka nishaan hai, Pakistan mein Rs
    answer = re.sub(r"₹\s*", "Rs ", answer)
    answer = re.sub(r"(\d[\d,]*)\s*PKR\b", r"Rs \1", answer)
    return replace_hindi_words(answer)


def quick_reply(message, language):
    """Sirf POORA message mel khaye to jawab, warna None."""
    text = " ".join(re.findall(r"[^\W\d_]+", message.lower()))
    if text in ROMAN_SMALL_TALK:
        language = "roman_urdu"
    for kind, phrases in SMALL_TALK.items():
        if text in phrases:
            store = current_business().get("display_name", "our store")
            return QUICK_REPLIES[kind][language].format(store=store)
    return None


def order_placed_message(order, language):
    text = ORDER_PLACED_MESSAGES[language].format(id=order["order_id"], total=f"{order['total']:,}")
    return text if order.get("delivery_fee") is not None else text + DELIVERY_PENDING[language]


# ---------- Agent loop ----------

def generate_response(message, history=None, db=None, context=None):
    language = conversation_language(message, history)
    print(f"[LANG] {language}")

    reply = quick_reply(message, language)
    if reply:
        print("[QUICK REPLY] 0 LLM requests")
        return reply

    input_items = list(history or [])
    input_items.append({"role": "user", "content": message})
    instructions = f"{SYSTEM_PROMPT}\n\n{LANGUAGE_INSTRUCTIONS[language]}"
    tools = business_tools()

    try:
        for round_number in range(MAX_TOOL_ROUNDS):
            started = time.perf_counter()
            response = create_response(
                "chat",
                instructions=instructions,
                input=input_items,
                tools=tools,
            )
            usage = response.usage
            details = getattr(usage, "input_tokens_details", None)
            cached = getattr(details, "cached_tokens", 0) or 0
            print(
                f"[LLM] round {round_number + 1}: {time.perf_counter() - started:.1f}s, "
                f"tokens={usage.total_tokens if usage else 'n/a'}, cached={cached}"
            )

            function_calls = [item for item in response.output if item.type == "function_call"]

            if not function_calls:
                answer = (response.output_text or "").strip()
                if not answer:
                    print("[LLM] empty reply from the model")
                    return EMPTY_REPLY_MESSAGES[language]
                return ensure_language(message, answer, history)

            input_items += response.output

            for call in function_calls:
                print(f"[TOOL CALL] {call.name}({call.arguments})")
                result = run_tool(call.name, call.arguments, db, context)
                print(f"[TOOL RESULT] {result}")

                # Order ban gaya: paigham code likhega, taa ke jhoota wada na ho
                if (
                    call.name == "place_order"
                    and result.get("order_id")
                    and not result.get("already_placed")
                ):
                    return order_placed_message(result, language)

                input_items.append({
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": json.dumps(result),
                })

        print(f"[LLM] stopped after {MAX_TOOL_ROUNDS} tool rounds")
        return FALLBACK_MESSAGE

    except RateLimitError as error:
        print(f"[LLM RATE LIMIT] {error}")
        return BUSY_MESSAGES[language]

    except Exception:
        print("[LLM ERROR] The model call failed:")
        traceback.print_exc()
        return FALLBACK_MESSAGE
