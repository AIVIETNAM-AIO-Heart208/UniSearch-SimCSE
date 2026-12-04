"""Map original source spans to model-sized chunks."""

from __future__ import annotations

import re
from typing import Pattern

_CLAUSE = re.compile(r"(?m)^[ \t]*(?:Khoản[ \t]+)?(\d+)[.)][ \t]+")


def clause_spans(text: str, pattern: Pattern[str]) -> list[tuple[int, int, int | None]]:
    """Return character ranges and the printed number of each clause."""
    boundaries = [(0, None)]
    boundaries.extend((match.start(), int(match[1])) for match in pattern.finditer(text))
    return [(start, end, number) for (start, number), (end, _) in
            zip(boundaries, boundaries[1:] + [(len(text), None)])]


def article_chunks(source, count_tokens, limit=256, overlap=24, clause_pattern=_CLAUSE):
    chunks = []
    for start, end, clause in clause_spans(source["text"], clause_pattern):
        for begin, stop in chunk_spans(source["text"], start, end, count_tokens, limit, overlap):
            chunks.append(dict(
                source, chunk_id=f"{source['article_id']}:{len(chunks):04d}",
                clause=clause, text=source["text"][begin:stop], char_start=begin, char_end=stop,
            ))
    return chunks


_WORD = re.compile(r"\S+")


def chunk_spans(text, start, end, count_tokens, limit, overlap=24, *, bounded=False):
    """Yield overlapping spans whose exact text fits the token budget."""
    words = list(_WORD.finditer(text, start, end))
    left = 0
    while left < len(words):
        begin = words[left].start()
        low, high = left + 1, len(words)
        best = left
        if bounded:
            # Probe nearby first so a long paragraph does not get repeatedly tokenized in full.
            probe = min(high, left + max(1, limit))
            while count_tokens(text[begin:words[probe - 1].end()]) <= limit:
                best = probe
                if best == high:
                    break
                probe = min(high, left + 2 * (best - left))
            low, high = best + 1, probe - 1
        while low <= high:
            middle = (low + high) // 2
            stop = words[middle - 1].end()
            if count_tokens(text[begin:stop]) <= limit:
                best = middle
                low = middle + 1
            else:
                high = middle - 1
        if best == left:
            raise ValueError(f"One word exceeds token limit at {begin}")
        yield begin, words[best - 1].end()
        if best == len(words):
            break
        left = max(left + 1, best - overlap)
