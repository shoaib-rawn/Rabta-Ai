from pathlib import Path

KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "knowledge"

MAX_CHUNK_WORDS = 120
OVERLAP_WORDS = 20


def split_long_text(text, max_words=MAX_CHUNK_WORDS, overlap=OVERLAP_WORDS):
    words = text.split()
    if len(words) <= max_words:
        return [text]

    pieces = []
    start = 0
    while start < len(words):
        end = start + max_words
        pieces.append(" ".join(words[start:end]))
        if end >= len(words):
            break
        start = end - overlap
    return pieces


def chunk_markdown(text, source):
    title_line, _, rest = text.strip().partition("\n")
    title = title_line.lstrip("# ").strip()

    chunks = []
    for section in rest.split("\n## "):
        section = section.strip()
        if not section:
            continue

        heading, _, body = section.partition("\n")
        heading = heading.lstrip("# ").strip()
        body = " ".join(body.split())
        if not body:
            continue

        for piece in split_long_text(body):
            chunks.append({
                "source": source,
                "heading": heading,
                "text": f"{title} > {heading}\n{piece}",
            })
    return chunks


def load_documents(business):
    folder = KNOWLEDGE_DIR / business
    documents = []
    for path in sorted(folder.glob("*.md")):
        documents.append({"source": path.name, "text": path.read_text(encoding="utf-8")})
    return documents


def build_chunks(business):
    chunks = []
    for document in load_documents(business):
        chunks.extend(chunk_markdown(document["text"], document["source"]))
    return chunks
