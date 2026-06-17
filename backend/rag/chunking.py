from typing import List


def load_faqs(file_path: str) -> str:
    """
    Load raw FAQ text from file
    """
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def chunk_faqs(raw_text: str) -> List[str]:
    """
    Split FAQ text into semantic chunks.
    Each Q&A pair becomes one chunk.
    """
    chunks = []
    current_chunk = []

    lines = raw_text.split("\n")

    for line in lines:
        line = line.strip()

        # Blank line = end of one Q&A block
        if not line:
            if current_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = []
        else:
            current_chunk.append(line)

    # Catch last chunk if file doesn't end with newline
    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks
