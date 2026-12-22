
import re


def _split_long_sentence(sentence: str, chunk_size: int) -> list[str]:
    """
    Hard-split a sentence only when it exceeds chunk_size.
    """
    parts = []

    for start in range(0, len(sentence), chunk_size):
        part = sentence[start:start + chunk_size].strip()

        if part:
            parts.append(part)

    return parts


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 200,
) -> list[str]:
    """
    Split text using paragraph and sentence boundaries.

    - Prefer paragraph boundaries.
    - Split large paragraphs into sentences.
    - Hard-split exceptionally long sentences.
    - Add character overlap between neighboring chunks.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be >= 0 and smaller than chunk_size"
        )

    text = text.strip()

    if not text:
        return []

    # Step 1: Split document into paragraphs.
    paragraphs = re.split(r"\n\s*\n", text)

    units = []

    # Step 2: Split paragraphs into sentence-level units.
    for paragraph in paragraphs:
        paragraph = paragraph.strip()

        if not paragraph:
            continue

        sentences = re.split(
            r"(?<=[.!?])\s+",
            paragraph,
        )

        for sentence in sentences:
            sentence = sentence.strip()

            if not sentence:
                continue

            # Step 3: Hard-split only oversized sentences.
            if len(sentence) > chunk_size:
                units.extend(
                    _split_long_sentence(sentence, chunk_size)
                )
            else:
                units.append(sentence)

    # Step 4: Pack units into chunks.
    chunks = []
    current_chunk = ""

    for unit in units:
        if not current_chunk:
            current_chunk = unit
            continue

        candidate = current_chunk + "\n" + unit

        if len(candidate) <= chunk_size:
            current_chunk = candidate
        else:
            chunks.append(current_chunk)

            # Step 5: Preserve some context from the previous chunk.
            if overlap > 0:
                available = chunk_size - len(unit) - 1

                if available > 0:
                    overlap_size = min(overlap, available)
                    overlap_text = current_chunk[-overlap_size:]

                    current_chunk = overlap_text + "\n" + unit
                else:
                    current_chunk = unit
            else:
                current_chunk = unit

    if current_chunk:
        chunks.append(current_chunk)

    return chunks
