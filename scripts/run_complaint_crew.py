import sys
import time
from pathlib import Path

from app.services.crew_service import build_complaint_crew, detect_reply_language

DEFAULT_FILE = Path("eval/complaints/keyboard_ord1001.txt")


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_FILE
    complaint_text = path.read_text(encoding="utf-8")
    reply_language = detect_reply_language(complaint_text)

    crew = build_complaint_crew()

    started = time.perf_counter()
    result = crew.kickoff(inputs={
        "complaint_text": complaint_text,
        "reply_language": reply_language,
    })
    seconds = time.perf_counter() - started

    print("\n" + "=" * 60)
    for task_output in result.tasks_output:
        print(f"\n### {task_output.agent}")
        print(task_output.raw)

    print("\n" + "=" * 60)
    print(f"Reply language: {reply_language}")
    print(f"Time taken: {seconds:.1f} seconds")
    print(f"Token usage: {result.token_usage}")


if __name__ == "__main__":
    main()
