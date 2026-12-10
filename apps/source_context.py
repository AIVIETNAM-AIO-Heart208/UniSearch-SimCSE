"""Find source-backed readings that complement an already ranked HCMUS excerpt."""

from __future__ import annotations

import re
from typing import NamedTuple

from simcse_lab.regulation_excerpts import source_window

if __package__:
    from .evidence_selection import _statutory_list_polarity, fold_vi, focus_tokens
else:
    from evidence_selection import _statutory_list_polarity, fold_vi, focus_tokens


_POINT = re.compile(r"(?im)^[ \t]*(?:\*\*)?([a-zđ])\)(?:\*\*)?[ \t]+")
_REFERENCE = re.compile(
    r"\b(?:(?:điểm\s+([a-zđ])\s+)?khoản\s+(\d+)\s+)?Điều\s+(\d+)\s+của\s+quy\s+chế\s+này\b",
    re.IGNORECASE,
)
_PROCEDURE = re.compile(r"\b(?:thu tuc|quy trinh|trinh tu|cac buoc)\b")
_DOSSIER_PROCEDURE = re.compile(r"\bho so\b.*\b(?:xu ly|giai quyet) (?:ra sao|(?:nhu )?the nao)\b")
_STEPS = (
    re.compile(r"\bthong bao\b.{0,32}\b(?:nop|xet|tiep nhan|lich|ket qua)\b"),
    re.compile(r"\b(?<!da )(?<!khong )(?:nop|gui)\b.{0,24}\b(?:ho so|don)\b"),
    re.compile(r"\b(?:tiep nhan|kiem tra|nhan)\b.{0,22}\bho so\b"),
    re.compile(r"\b(?:ban hanh|ra)\s+quyet dinh\s+(?!(?:ve viec )?thanh lap\b)"),
)
_REQUIREMENTS = re.compile(r"\b(?:duoc xem xet|de duoc .{1,75}?\bphai)\b")


class Reading(NamedTuple):
    article_id: str
    clause_id: str | None
    number: int | None
    point: str | None
    start: int
    end: int


def _clauses(article_id, source):
    return [Reading(article_id, cid, number, None, left, right)
            for cid, (left, right, number) in source.clauses.items() if number is not None]


def _points(text, clause):
    markers = list(_POINT.finditer(text, clause.start, clause.end))
    ends = [mark.start() for mark in markers[1:]] + [clause.end]
    return [clause._replace(point=mark[1].lower(), start=mark.start(), end=end)
            for mark, end in zip(markers, ends)]


def topic_matches(question, title):
    terms = fold_vi(title).split()
    q = f" {fold_vi(question)} "
    return any(f" {first} {second} " in q and focus_tokens(f"{first} {second}")
               for first, second in zip(terms, terms[1:]))


def explicit_readings(chunk, sources):
    """Resolve only explicit intra-document references from a verified clause."""
    source = sources.get(chunk["article_id"])
    verified = source_window(chunk, source) if source is not None else None
    if verified is None:
        return []
    cid, start, end = verified
    readings = []
    for point, clause, article in _REFERENCE.findall(source.text[start:end]):
        article_id = f"{chunk['doc_id']}:dieu-{int(article)}"
        target = sources.get(article_id)
        if target is None or target.doc_id != source.doc_id:
            continue
        if clause:
            options = [item for item in _clauses(article_id, target) if item.number == int(clause)]
            if len(options) != 1:
                continue
            candidates = (_points(target.text, options[0]) if point else options)
            exact = [item for item in candidates if not point or item.point == point.lower()]
            if len(exact) != 1:
                continue
            reading = exact[0]
        else:
            if article_id == chunk["article_id"]:
                continue
            bounds = list(target.clauses.values())
            reading = Reading(article_id, None, None, None, min(b[0] for b in bounds), max(b[1] for b in bounds))
        if reading.article_id != chunk["article_id"] or reading.clause_id != cid:
            readings.append(reading)
    return list(dict.fromkeys(readings))


def procedure_readings(question, group, sources):
    """Pick attested steps from a uniquely applicable article in the displayed group."""
    if not (_PROCEDURE.search(fold_vi(question)) or any(
        _DOSSIER_PROCEDURE.search(fold_vi(part)) for part in re.split(r"[.?!;\n]+", question)
    )):
        return []
    primary = group[0][0]
    candidates = []
    for chunk, _ in group:
        article = chunk["article_id"]
        source = sources.get(article)
        if (chunk["doc_id"] != primary["doc_id"] or source is None or source_window(chunk, source) is None
                or not topic_matches(question, chunk["article_title"])):
            continue
        clauses = _clauses(article, source)
        if not clauses or not any(_PROCEDURE.search(fold_vi(source.text[c.start:c.end])) for c in clauses):
            continue
        stages = {}
        for clause in clauses:
            for reading in _points(source.text, clause) or [clause]:
                text = fold_vi(source.text[reading.start:reading.end])
                for stage, pattern in enumerate(_STEPS):
                    if pattern.search(text):
                        stages.setdefault(stage, reading)
        if 1 in stages and 2 in stages and len(stages) >= 3:
            candidates.append(sorted(set(stages.values()), key=lambda item: item.start))
    return candidates[0] if len(candidates) == 1 else []


def condition_readings(question, chapter, source, *, intent):
    """Include express prerequisites for a condition question that names the chapter."""
    if intent not in {"positive", "neutral"} or not topic_matches(question, chapter["article_title"]):
        return []
    if source is None:
        return []
    return [c for c in _clauses(chapter["article_id"], source)
            if _REQUIREMENTS.search(fold_vi(source.text[c.start:c.end]))]


def is_indirect_evidence(question, chunk, sources, *, intent):
    if intent != "negative" or not topic_matches(question, chunk["article_title"]):
        return False
    source = sources.get(chunk["article_id"])
    verified = source_window(chunk, source) if source is not None else None
    return (verified is not None
            and _statutory_list_polarity(source.text[verified[1]:verified[2]]) == "positive")
