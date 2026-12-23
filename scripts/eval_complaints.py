import json
import time
from pathlib import Path

from app.services.crew_service import build_complaint_crew, detect_reply_language
from app.services.guardrails import review_draft

CASES_FILE = Path(__file__).resolve().parent.parent / "eval" / "complaint_cases.json"
CHECK_NAMES = ["order_id", "findings", "reply_language", "no_forbidden_words", "required_words"]


def finding_ok(policy_check, keywords, label):
    for line in policy_check.splitlines():
        lowered = line.lower()
        if label.lower() in lowered and any(keyword in lowered for keyword in keywords):
            return True
    return False


def evaluate_case(case):
    reply_language = detect_reply_language(case["complaint_text"])
    crew = build_complaint_crew(verbose=False)

    started = time.perf_counter()
    output = crew.kickoff(inputs={
        "complaint_text": case["complaint_text"],
        "reply_language": reply_language,
    })
    seconds = time.perf_counter() - started

    analysis, policy_check, draft = [task.raw for task in output.tasks_output]
    lowered_draft = draft.lower()
    required = case["draft_must_contain_any"]

    checks = {
        "order_id": f"ORDER_ID: {case['expected_order_id']}" in analysis,
        "findings": all(
            finding_ok(policy_check, f["keywords"], f["label"]) for f in case["findings"]
        ),
        "reply_language": detect_reply_language(draft).startswith(case["reply_language"]),
        "no_forbidden_words": not any(
            word.lower() in lowered_draft for word in case["draft_must_not_contain"]
        ),
        "required_words": any(word in lowered_draft for word in required) if required else True,
    }
    metrics = {
        "seconds": round(seconds, 1),
        "tokens": output.token_usage.total_tokens,
        "flags": review_draft(draft),
        "draft": draft,
    }
    return checks, metrics


def main():
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    totals = {name: 0 for name in CHECK_NAMES}
    all_seconds, all_tokens = [], []

    for case in cases:
        checks, metrics = evaluate_case(case)
        all_seconds.append(metrics["seconds"])
        all_tokens.append(metrics["tokens"])

        marks = "  ".join(f"{name}={'PASS' if ok else 'FAIL'}" for name, ok in checks.items())
        print(f"\n[{case['id']}]  {metrics['seconds']}s  {metrics['tokens']} tokens")
        print(f"  {marks}")
        if metrics["flags"]:
    
         if not all(checks.values()):
            print(f"  draft: {metrics['draft'][:400]}")
            print(f"  review_flags: {metrics['flags']}")

        for name, ok in checks.items():
            totals[name] += 1 if ok else 0

    n = len(cases)
    print("\n" + "=" * 60)
    for name in CHECK_NAMES:
        print(f"{name:20} {totals[name]}/{n}  ({totals[name] / n:.0%})")
    print(f"{'avg seconds':20} {sum(all_seconds) / n:.1f}")
    print(f"{'avg tokens':20} {sum(all_tokens) / n:.0f}")


if __name__ == "__main__":
    main()
