"""Conservative, non-hardcoded within-article evidence selection (Guarded A2).

Operates strictly at the application layer *after* raw retrieval ranking:
- Never modifies article ranks, article scores, document scope, edition scope,
  corpus text, backbone embeddings, weights, thresholds, or graduation rule A.
- Never merges or moves chunks across different articles or documents.
- Only replaces a raw retrieved chunk inside the same structured article when
  explicit structural, semantic, lexical-grounding, polarity, and secondary-clause
  guards all agree that the candidate is stronger direct evidence.
- Returns explicit SelectionDecision metadata for every replacement so the UI
  clearly separates the raw retrieved chunk from the selected chunk.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from simcse_lab.retrieval.search import _scale


@dataclass(frozen=True)
class SelectionConfig:
    """Deterministic guard thresholds for conservative within-article selection."""

    enabled: bool = True
    cos_margin: float = 0.10
    heading_cos_margin: float = 0.10
    min_cos: float = 0.62
    min_query_tokens: int = 4
    min_shared_terms: int = 1
    min_focus_coverage: float = 0.50
    min_enum_items: int = 2


DEFAULT_CONFIG = SelectionConfig()


@dataclass(frozen=True)
class SelectionDecision:
    """Auditable record describing a single within-article chunk replacement."""

    article_id: str
    original_chunk_id: str
    selected_chunk_id: str
    rule: str
    badge: str
    reason: str
    original_cosine: float
    selected_cosine: float
    original_score: float
    selected_score: float
    shared_terms: tuple[str, ...]
    polarity: str


# Generic Vietnamese functional words and question scaffolding excluded when
# measuring content-term overlap (zero topic/article/clause hardcoding).
_BOILERPLATE_TOKENS = frozenset({
    "a", "ai", "bao", "bi", "biet", "bo", "cac", "can", "cau", "chi", "cho",
    "co", "cong", "cua", "cu", "da", "dang", "dap", "dat", "day", "de", "den",
    "dieu", "du", "duoc", "em", "gi", "gom", "hay", "hoc", "hoi", "hop", "khi",
    "khong", "kien", "la", "lam", "ma", "minh", "mot", "muc", "muon", "nao",
    "nay", "neu", "nguoi", "nhau", "nhu", "nhung", "phai", "qua", "quy", "ra",
    "sao", "sau", "se", "sinh", "tai", "the", "theo", "thi", "thoa", "toi",
    "trong", "truong", "tu", "ung", "va", "vao", "vay", "ve", "vien", "voi",
    "xin", "yeu", "dinh",
})

# Explicit general Vietnamese condition/case-seeking discourse cues.
_ASK_LIST_INTENT_RE = re.compile(
    r"\b("
    r"dieu kien"
    r"|yeu cau"
    r"|tieu chuan"
    r"|truong hop nao"
    r"|nhung truong hop"
    r"|cac truong hop"
    r"|khi nao (?:duoc|bi|phai|sinh vien duoc|sinh vien bi|sinh vien phai|nguoi hoc duoc|nguoi hoc bi|nguoi hoc phai)"
    r"|can (?:nhung gi|gi|dat|dap ung|thoa|co nhung gi|co gi)"
    r"|thoa (?:nhung |cac )?(?:dieu kien|yeu cau)"
    r"|dap ung (?:nhung |cac )?(?:dieu kien|yeu cau)"
    r"|gom nhung (?:muc|noi dung|dieu kien|truong hop) nao"
    r")\b"
)

# Diacritic pairs whose ASCII fold collides with condition-seeking cues
# (e.g. "cần đặt [mượn micro]" vs "cần đạt [tín chỉ]").
_ASK_INTENT_DIACRITIC_EXCLUDE_RE = re.compile(r"\bcần\s+(?:đặt|thoa)\b")
_SENTENCE_YESNO_RE = re.compile(r"\bco (?:duoc|bi|phai|can) .{0,80} khong\b")
_AVOIDANCE_PATTERN = r"(?:de|tranh) (?:(?:sinh vien|nguoi hoc) )?khong bi|dieu kien khong bi"
_AVOIDANCE_RE = re.compile(rf"\b(?:{_AVOIDANCE_PATTERN})\b")

# Disqualifying qualifiers: user asks procedure, authority, ranking, deadline,
# fee, exception, reissuance, consequence, yes/no confirmation, avoidance phrasing,
# or an explicit clause/point citation rather than a general condition/case enumeration.
_NON_LIST_QUALIFIER_RE = re.compile(
    r"\b("
    r"thu tuc|ho so|quy trinh|cac buoc|buoc nao|nop don|giay to|bieu mau|lam the nao|o dau"
    r"|ai ky|ai duyet|ai quyet dinh|tham quyen|hoi dong|ban thu ky|phong nao|khoa nao|bo phan|don vi nao"
    r"|xep loai|xep hang|phan loai|phan hang|(?:hang|loai) (?:gioi|kha|xuat sac|trung binh)|ha bac"
    r"|thang diem|cach tinh|cong thuc|bang diem|chung nhan tam thoi"
    r"|mat bang|cap lai|ban sao|chinh sua|thu hoi|in bang"
    r"|bao lau|thoi han|may ngay|may thang|may dot|lich xet|thoi diem nao|han chot|keo dai|toi da|toi thieu bao nhieu"
    r"|le phi|hoc phi|chi phi|bao nhieu tien|muc thu"
    r"|xoa ten|ban hanh|thong bao|phuc khao|quay lai|tro lai|tiep nhan"
    r"|ngoai le|ngoai tru|tru truong hop|dac cach"
    r"|khoan [0-9]+|diem [a-z]\b"
    r"|khac nhau|so sanh|chi tiet|dinh nghia|la bao nhieu"
    rf"|{_AVOIDANCE_PATTERN}"
    r"|co bat buoc"
    r")\b"
)

# General positive vs negative normative predicate polarity markers.
_POS_VERB_SEQ = (
    r"(?:xet|cong nhan|cap|dang ky|hoc|hoan|nghi|bao luu|chuyen|mien"
    r"|du thi|tham gia|khen thuong|tiep nhan|bao ve|giao|phep|tinh)"
)
_NEGATED_POSITIVE_RE = re.compile(
    rf"\b(?:khong|chua)\s+(?:"
    rf"(?:co\s+)?du\s+dieu\s+kien(?:\s+(?:va\s+)?{_POS_VERB_SEQ}){{0,3}}"
    rf"|duoc(?:\s+(?:va\s+)?{_POS_VERB_SEQ}){{1,3}}"
    rf"|duoc\s+(?:tot nghiep|ra truong)"
    rf"|(?:co\s+)?the\s+nop\s+ho\s+so"
    rf"|tot nghiep|ra truong"
    rf")(?:\s+(?:bang\s+)?(?:tot nghiep|ra truong))?\b"
)
_POSITIVE_PREDICATE_RE = re.compile(
    r"\b("
    r"duoc xet|duoc cong nhan|duoc cap|duoc dang ky|duoc hoc|duoc hoan|duoc nghi"
    r"|duoc bao luu|duoc chuyen|duoc mien|duoc du thi|duoc tham gia|duoc khen thuong"
    r"|duoc tiep nhan|duoc bao ve|duoc giao|duoc phep|duoc tinh|co the nop ho so"
    r")\b"
)
_GRADUATION_TOPIC_RE = re.compile(r"\b(?:(?<!hang )(?<!loai )(?<!bang )tot nghiep|ra truong)\b")
_NEGATIVE_PREDICATE_RE = re.compile(
    r"\b("
    r"bi buoc|buoc thoi|cho thoi hoc|bi canh bao|canh bao hoc|bi loai|loai khoi|bi dinh chi|dinh chi"
    r"|bi ky luat|ky luat|vi pham|bi huy|huy ket qua|bi xoa ten|xoa ten|bi duoi"
    r"|bi giam|ha bac"
    r"|khong duoc xet|khong duoc cap|khong duoc du thi|khong duoc phep|khong du dieu kien"
    r"|chua du dieu kien|khong tot nghiep|chua tot nghiep"
    r"|bi thu hoi|bi tu choi|bi xu ly|bi cam thi"
    r")\b"
)
_MAIN_VERB_NEGATIVE_RE = re.compile(
    r"\b(?:khi nao|truong hop nao)\s+(?:sinh vien|nguoi hoc)?\s*(?:se\s+)?"
    r"(?:bi|vi pham|(?:khong|chua)\s+(?:duoc|du dieu kien))\b"
)
_MAIN_VERB_POSITIVE_RE = re.compile(
    r"\b(?:khi nao|truong hop nao|dieu kien(?:\s+de)?)\s+(?:sinh vien|nguoi hoc)?\s*(?:se\s+)?duoc\b"
)

_EXPLICIT_REF_RE = re.compile(r"\b(?:khoan\s+[0-9]+|diem\s+[a-z])\b")

# Vietnamese statutory lead introducing an enumerated condition/case clause.
_STATUTORY_LIST_LEAD_RE = re.compile(
    r"(?:"
    r"(?:"
    r"khi\s+(?:da\s+|(?:sinh vien|nguoi hoc)\s+(?:da\s+)?)?(?:co du|dap ung|thoa|vi pham)"
    r"|(?:neu|khi)\s+(?:vi pham|thuoc|co du|dap ung)"
    r"|thuoc(?:\s+mot\s+trong|\s+vao)?"
    r"|trong\s+cac"
    r"|duoc\s+[^:.]{0,60}\s+(?:neu|khi)"
    r"|bi\s+[^:.]{0,50}\s+(?:neu|khi|trong\s+cac)"
    r")[^:.]{0,70}(?:dieu kien|truong hop|yeu cau|tieu chuan)[^:.]{0,30}:"
    r"|(?:^|[.)]\s+)(?:cac\s+)?(?:dieu kien|tieu chuan)\s+(?:de|xet|duoc|cong nhan|cap)[^:.]{0,80}:"
    # Conditional subject, then outcome before the colon: "người học có đủ ... sau đây có thể ...:".
    r"|(?<!khong )(?<!chua )\b(?:co\s+du|dap\s+ung(?:\s+du)?|thoa(?:\s+man)?)"
    r"\s+(?:(?:cac|nhung)\s+)?(?:dieu\s+kien|yeu\s+cau|tieu\s+chuan)"
    r"\s+sau(?:\s+day)?\s*,?\s+(?:thi\s+)?(?P<outcome>(?:co\s+the|duoc|se|phai|khong|chua)\s+[^:.]{1,100}):"
    r")"
)
_NUMBERED_CLAUSE_START_RE = re.compile(r"^\s*\d+[.)]\s+")

# Signals indicating a raw non-list clause is a secondary reference (procedure,
# deciding body, notice, consequence, duration cap, or back-reference to
# "đủ điều kiện" rather than enumerating the conditions themselves).
_SECONDARY_CLAUSE_RE = re.compile(
    r"\b("
    r"quy trinh|thu tuc|hoi dong|ban thu ky|hieu truong|ban hanh quyet dinh|ky quyet dinh"
    r"|ra quyet dinh|se thong bao|thong bao cho|se bi xoa ten|xoa ten khoi"
    r"|thoi gian toi da|cham nhat|sau khi du dieu kien|nhung sinh vien du dieu kien"
    r"|sinh vien du dieu kien|neu du dieu kien|chua du dieu kien|thuoc dien bi"
    r")\b"
)


def fold_vi(text: str) -> str:
    """Lowercase Vietnamese text and strip diacritics, keeping ASCII alphanumerics."""
    decomposed = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(re.findall(r"[a-z0-9]+", stripped))


def _fold_keep_punct(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(stripped.split())


def is_heading_only(chunk: dict) -> bool:
    """Return True strictly when a chunk contains *only* an article heading line.

    Substantive unnumbered chunks (`clause is None`) such as standalone rules,
    definitions, preambles ending in prose, or plain-text paragraphs return False.
    """
    if chunk.get("clause") is not None or chunk.get("article") is None:
        return False
    raw_title = chunk.get("article_title")
    if not raw_title:
        raw_title = chunk.get("title") or ""
    title = unicodedata.normalize("NFC", " ".join(raw_title.split()))
    if not title:
        return False
    text = unicodedata.normalize("NFC", " ".join(chunk["text"].strip("#* ").split()))
    pattern = rf"Điều\s+{re.escape(str(chunk['article']))}(?:\s*[.:–—-])?\s*{re.escape(title)}"
    return re.fullmatch(pattern, text, re.IGNORECASE) is not None


def _text_polarity(folded: str, *, graduation_topic: bool = False) -> str:
    has_negated_pos = bool(_NEGATED_POSITIVE_RE.search(folded))
    residual = _NEGATED_POSITIVE_RE.sub(" ", folded) if has_negated_pos else folded
    has_pos = bool(_POSITIVE_PREDICATE_RE.search(residual) or
                   (graduation_topic and _GRADUATION_TOPIC_RE.search(residual)))
    has_neg = has_negated_pos or bool(_NEGATIVE_PREDICATE_RE.search(folded))
    if has_pos and has_neg:
        return "mixed"
    if has_pos:
        return "positive"
    if has_neg:
        return "negative"
    return "unknown"


def _question_polarity(folded: str, *, graduation_topic: bool = False) -> str:
    # Explicit question verbs distinguish the requested outcome from conditions in the question.
    positive = bool(_MAIN_VERB_POSITIVE_RE.search(folded))
    negative = bool(_MAIN_VERB_NEGATIVE_RE.search(folded))
    polarity = _text_polarity(folded, graduation_topic=graduation_topic and not (positive or negative))
    if (positive and negative) or polarity == "mixed":
        return "mixed"
    if positive or negative:
        return "positive" if positive else "negative"
    return "neutral" if polarity == "unknown" else polarity


def query_list_intent(question: str, *, min_query_tokens: int = 4) -> str | None:
    """Classify the direction of a condition-list query, or return None for other intents."""
    folded = fold_vi(question)
    tokens = folded.split()
    if len(tokens) < min_query_tokens:
        return None
    if _NON_LIST_QUALIFIER_RE.search(folded):
        return None
    if any(_SENTENCE_YESNO_RE.search(fold_vi(part)) for part in re.split(r"[.?!;\n]+", question)):
        return None
    intent_text = _ASK_INTENT_DIACRITIC_EXCLUDE_RE.sub(" ", unicodedata.normalize("NFC", question.casefold()))
    if not _ASK_LIST_INTENT_RE.search(fold_vi(intent_text)):
        return None
    # Require at least one content-bearing word beyond generic question scaffolding.
    if not focus_tokens(folded):
        return None
    return _question_polarity(folded, graduation_topic=True)


def focus_tokens(folded_text: str) -> set[str]:
    """Return unique folded alphanumeric tokens excluding generic scaffolding."""
    return {tok for tok in folded_text.split() if len(tok) >= 2 and tok not in _BOILERPLATE_TOKENS}


def _statutory_list_polarity(text: str, *, min_enum_items: int = 2) -> str | None:
    """If text is a statutory condition/case enumeration with enough enumerated items,
    return the normative polarity of its lead line; otherwise return None.
    """
    folded_punct = _fold_keep_punct(text)
    match = _STATUTORY_LIST_LEAD_RE.search(folded_punct)
    if not match:
        return None
    # Count distinct bullet/letter items on the portion following the matched colon.
    lead_folded = folded_punct[:match.end()]
    colon_index = lead_folded.count(":")
    pos = -1
    for _ in range(colon_index):
        pos = text.find(":", pos + 1)
        if pos == -1:
            return None
    body = text[pos + 1:]
    if not body.strip():
        return None
    items = re.findall(r"(?:^|[\n\r;])\s*(?:[a-h][.)]|[-+])\s+\S", body, re.IGNORECASE)
    if len(items) < min_enum_items:
        # Handle single-line PDF extractions while ignoring statutory cross-references ("điểm a) và điểm b)").
        body_folded = _fold_keep_punct(body)
        inline_letters = re.findall(r"(?:^|(?<!\bdiem)(?<!\bmuc)(?<!\bkhoan) )([a-h])[.)] \S", body_folded)
        inline_set = set(inline_letters)
        if len(inline_set) < min_enum_items or (min_enum_items >= 2 and "a" not in inline_set):
            return None
    boundary = -1
    for sep in re.finditer(r"[.?!;](?:\s+|$)", folded_punct[:match.start()]):
        boundary = sep.end()
    lead_sentence = match.group("outcome") or lead_folded[max(0, boundary):]
    return _text_polarity(fold_vi(lead_sentence), graduation_topic=True)


def is_secondary_clause(chunk: dict) -> bool:
    """Return True when a non-list clause is a continuation fragment or secondary reference."""
    text = chunk["text"]
    if chunk.get("clause") is not None and not _NUMBERED_CLAUSE_START_RE.match(text):
        return True
    return bool(_SECONDARY_CLAUSE_RE.search(fold_vi(text)))


def _chunk_scores(index, scores, *, weight: float | None, scale_degenerate: bool = False) -> list[float]:
    lexical, dense = scores
    if weight == 1:
        return [float(x) for x in lexical]
    if weight is None or weight == 0:
        return [float(x) for x in dense]
    art_lex = [max(lexical[i] for i in idxs) for idxs in index.groups.values()]
    art_den = [max(dense[i] for i in idxs) for idxs in index.groups.values()]
    sb = _scale(art_lex, fallback=lexical if scale_degenerate else None)
    sd = _scale(art_den, fallback=dense if scale_degenerate else None)
    return [float(weight * sb(lexical[i]) + (1 - weight) * sd(dense[i])) for i in range(len(index.chunks))]


def _compatible_polarity(query_pol: str, clause_pol: str) -> bool:
    return clause_pol in {"positive", "negative"} and query_pol in {"neutral", clause_pol}


def select_evidence(
    index,
    scores,
    ranked,
    question: str,
    *,
    weight: float | None,
    config: SelectionConfig = DEFAULT_CONFIG,
    scale_degenerate: bool = False,
) -> tuple[list[tuple[str, float, str]], dict[str, SelectionDecision]]:
    """Apply Guarded A2 conservative within-article evidence selection.

    Returns (updated_ranked, decisions_by_article_id). Every article_id and
    article score in updated_ranked matches ranked in exact order.
    """
    normalized = [(article, score, chunk_id) for article, score, chunk_id in ranked]
    if not config.enabled or not normalized or not question.strip():
        return normalized, {}

    lexical, dense = scores
    combined = _chunk_scores(index, scores, weight=weight, scale_degenerate=scale_degenerate)
    idx_by_chunk = {chunk["chunk_id"]: i for i, chunk in enumerate(index.chunks)}
    q_folded = fold_vi(question)
    q_token_count = len(q_folded.split())
    has_explicit_ref = bool(_EXPLICIT_REF_RE.search(q_folded))
    q_focus = focus_tokens(q_folded)
    q_intent = query_list_intent(question, min_query_tokens=config.min_query_tokens)
    q_direction = q_intent or _question_polarity(q_folded)
    require_direct = q_intent is not None or (
        q_direction in {"positive", "negative"} and not _NON_LIST_QUALIFIER_RE.search(q_folded)
    )
    allow_heading = (not has_explicit_ref and q_direction != "mixed" and not _AVOIDANCE_RE.search(q_folded)
                     and q_token_count >= max(3, config.min_query_tokens - 1))
    lexical_only = weight == 1

    updated: list[tuple[str, float, str]] = []
    decisions: dict[str, SelectionDecision] = {}

    for article_id, article_score, orig_id in normalized:
        orig_i = idx_by_chunk.get(orig_id)
        if orig_i is None:
            updated.append((article_id, article_score, orig_id))
            continue
        orig = index.chunks[orig_i]
        # Never rewrite unstructured chunks (e.g. plain TXT or front-matter without an article).
        if orig.get("article") is None:
            updated.append((article_id, article_score, orig_id))
            continue
        orig_doc = orig.get("doc_id")
        numbered = [
            i for i in index.groups.get(article_id, ())
            if index.chunks[i].get("clause") is not None
            and index.chunks[i].get("doc_id") == orig_doc
        ]
        if not numbered:
            updated.append((article_id, article_score, orig_id))
            continue

        orig_heading = is_heading_only(orig)
        # Preserve substantive unnumbered chunks (clause=None with body text, rules, numbers, or preambles).
        if orig.get("clause") is None and not orig_heading:
            updated.append((article_id, article_score, orig_id))
            continue

        working_i = orig_i
        rule = ""
        shared_used: tuple[str, ...] = ()
        pol_used = "unknown"
        list_polarities = {}
        if (orig_heading and allow_heading) or q_intent is not None:
            list_polarities = {
                i: _statutory_list_polarity(index.chunks[i]["text"], min_enum_items=config.min_enum_items)
                for i in numbered
            }

        # Rule G1: A heading may open a compatible clause. On list queries, G2 vets enumerations.
        if orig_heading and allow_heading:
            g1_pool = []
            for i in numbered:
                candidate = index.chunks[i]
                folded = fold_vi(candidate["text"])
                list_pol = list_polarities[i]
                candidate_pol = list_pol or _text_polarity(folded, graduation_topic=q_intent is not None)
                if list_pol is not None:
                    if q_intent is not None or not _compatible_polarity(q_direction, list_pol):
                        continue
                elif q_intent is not None or q_direction != "neutral":
                    if not _compatible_polarity(q_direction, candidate_pol):
                        continue
                    if require_direct and is_secondary_clause(candidate):
                        continue
                c_focus = focus_tokens(folded)
                shared = sorted(q_focus & c_focus)
                if lexical_only:
                    if lexical[i] > 0 and (not q_focus or len(shared) >= config.min_shared_terms):
                        g1_pool.append((i, shared, candidate_pol))
                else:
                    if (dense[i] >= config.min_cos
                            and dense[i] >= dense[orig_i] - config.heading_cos_margin
                            and (lexical[i] > 0 or not q_focus or len(shared) >= config.min_shared_terms)):
                        g1_pool.append((i, shared, candidate_pol))
            if g1_pool:
                best_i, best_shared, pol_used = max(
                    g1_pool,
                    key=lambda pair: (combined[pair[0]], float(dense[pair[0]]) if not lexical_only else 0.0, -pair[0]),
                )
                working_i = best_i
                rule = "G1_heading_only"
                shared_used = tuple(best_shared)

        # Rule G2: Secondary non-list clause on an unambiguous condition/case query ->
        # competitive statutory enumeration clause with compatible polarity & lexical grounding.
        if q_intent in {"positive", "negative", "neutral"}:
            working = index.chunks[working_i]
            if orig_heading or (list_polarities.get(orig_i) is None and is_secondary_clause(orig)):
                orig_focus_hits = q_focus & focus_tokens(fold_vi(working["text"]))
                max_cos = max([float(dense[orig_i]), *(float(dense[i]) for i in numbered)])
                g2_pool = []
                for i in numbered:
                    cand_text = index.chunks[i]["text"]
                    cand_pol = list_polarities[i]
                    if cand_pol is None or not _compatible_polarity(q_intent, cand_pol):
                        continue
                    if lexical[i] <= 0:
                        continue
                    c_focus = focus_tokens(fold_vi(cand_text))
                    shared = sorted(q_focus & c_focus)
                    if len(shared) < config.min_shared_terms:
                        continue
                    if orig_focus_hits and (len(shared) / len(orig_focus_hits)) < config.min_focus_coverage:
                        continue
                    if not lexical_only:
                        if float(dense[i]) < config.min_cos or float(dense[i]) < max_cos - config.cos_margin:
                            continue
                    key = (len(shared), float(dense[i]) if not lexical_only else float(lexical[i]),
                           combined[i], -i)
                    g2_pool.append((key, i, tuple(shared), cand_pol))
                if g2_pool:
                    _, best_i, best_shared, best_pol = max(g2_pool, key=lambda item: item[0])
                    if best_i != orig_i:
                        working_i = best_i
                        rule = "G2_statutory_list"
                        shared_used = best_shared
                        pol_used = best_pol

        if working_i != orig_i and rule:
            chosen_id = index.chunks[working_i]["chunk_id"]
            if rule == "G1_heading_only":
                badge = "Chọn Khoản nội dung"
                reason = (
                    "Đoạn truy xuất gốc chỉ chứa tiêu đề Điều; đã chọn Khoản đánh số có điểm gốc cao nhất "
                    "trong các Khoản cùng Điều đáp ứng điều kiện chọn lọc. Điểm và thứ hạng Điều giữ nguyên."
                )
            else:
                badge = "Chọn Khoản điều kiện"
                reason = (
                    "Câu hỏi tìm điều kiện/trường hợp chung còn đoạn truy xuất gốc là trích dẫn phụ hoặc tiêu đề; "
                    "đã chọn Khoản liệt kê điều kiện/trường hợp có hướng phù hợp và đủ độ phủ từ khóa trong cùng Điều. "
                    "Điểm và thứ hạng Điều giữ nguyên."
                )
            decisions[article_id] = SelectionDecision(
                article_id=article_id,
                original_chunk_id=orig_id,
                selected_chunk_id=chosen_id,
                rule=rule,
                badge=badge,
                reason=reason,
                original_cosine=float(dense[orig_i]),
                selected_cosine=float(dense[working_i]),
                original_score=combined[orig_i],
                selected_score=combined[working_i],
                shared_terms=shared_used,
                polarity=pol_used,
            )
            updated.append((article_id, article_score, chosen_id))
        else:
            updated.append((article_id, article_score, orig_id))

    return updated, decisions
