import re

RISKY_PATTERNS = {
    "promises compensation": r"\b(refund|discount|voucher|coupon|compensation|cashback)\b",
    "mentions a replacement (check eligibility)": r"\b(replace|replacement)\b",
    "claims an entitlement": r"\b(entitled|entitlement|haq)\b",
    "mentions an unstated timeline": r"\b(right away|promptly|shortly|immediately|jaldi|foran)\b",
    "mentions a procedure not in policy": r"standard procedure",
    "contains contact details": r"(@|\+92|https?://)",
    "contains a Hindi word in an Urdu reply": r"\b(kripya|dhanyavaad|kshama)\b",
}

MAX_REPLY_WORDS = 120


def review_draft(draft):
    flags = []
    lowered = draft.lower()
    for reason, pattern in RISKY_PATTERNS.items():
        if re.search(pattern, lowered):
            flags.append(reason)
    if len(draft.split()) > MAX_REPLY_WORDS:
        flags.append(f"longer than {MAX_REPLY_WORDS} words")
    return flags
