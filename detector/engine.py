"""Step 4: put it together - filter files, compare every pair, rank, group."""
import math
from collections import Counter
from itertools import combinations

from .compare import cosine, find_passages, tfidf_vectors
from .reworded import find_reworded, prepare, split_sentences
from .textproc import clean, ngrams, tokenize

DEFAULTS = {"phrase_length": 5, "min_words": 40}
MAX_WORDS = 30000  # about 60 pages; longer files would make every comparison slow


def _setting(settings, name, low, high):
    """Read a number from the user's settings; fall back safely if it is bad."""
    try:
        value = int(settings.get(name, DEFAULTS[name]))
    except (TypeError, ValueError, OverflowError):
        value = DEFAULTS[name]
    return max(low, min(high, value))


def level_of(score, longest, reworded=0):
    if score >= 60:
        return "High"
    if longest >= 40 or score + reworded >= 30:
        return "Medium"
    if score >= 10 or reworded >= 10:
        return "Low"
    return "Minimal"


def _plural(count, word):
    return f"{count} {word}{'' if count == 1 else 's'}"


def _explain(pair, k):
    """Say in plain English why a pair got its score."""
    parts = []
    if pair["passages"]:
        parts.append(
            f"{pair['matched_words']} words match exactly in {_plural(len(pair['passages']), 'passage')}; "
            f"the longest is {pair['longest']} words in a row. "
            f"This covers {pair['share_a']}% of {pair['a']} and {pair['share_b']}% of {pair['b']}.")
    else:
        parts.append(f"No shared phrase of {k} or more words.")
    if pair["reworded_passages"]:
        count = len(pair["reworded_passages"])
        parts.append(f"{_plural(count, 'sentence')} {'looks' if count == 1 else 'look'} reworded "
                     "(underlined): the words or their order are largely the same.")
    elif not pair["passages"] and pair["vocabulary"] >= 50:
        parts.append("The vocabulary is close, which is usual for the same topic; read both if unsure.")
    return " ".join(parts)


def _groups(pairs):
    """Connect files that share a lot: if A~B and B~C, they form one group (union-find)."""
    parent = {}

    def root(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for pair in pairs:
        if pair["level"] in ("High", "Medium"):
            parent[root(pair["a"])] = root(pair["b"])
    members = {}
    for name in list(parent):
        members.setdefault(root(name), []).append(name)
    return sorted((sorted(g) for g in members.values() if len(g) > 2), key=len, reverse=True)


def _unique(name, taken):
    """Two uploaded files can share a name; number the later ones."""
    candidate, number = name, 2
    while candidate in taken:
        candidate = f"{name} ({number})"
        number += 1
    taken.add(candidate)
    return candidate


def _load(files):
    docs, taken = [], set()
    for name, raw in files:
        text, hidden, disguised = clean(raw)
        tokens = tokenize(text)
        docs.append({"name": _unique(name, taken), "text": text, "tokens": tokens,
                     "words": [t[0] for t in tokens],
                     "hidden": hidden, "disguised": disguised})
    return docs


def _mark_ignored(docs, k, min_words, ignore_common, question_grams):
    """Replace words that must not count as evidence with None."""
    # A phrase found in almost every submission (headings, a template) is not
    # evidence of copying between two particular students.
    common = set()
    candidates = [d for d in docs if min_words <= len(d["words"]) <= MAX_WORDS]
    if ignore_common and len(candidates) >= 5:
        seen = Counter()
        for d in candidates:
            seen.update(set(ngrams(d["words"], k)))
        limit = math.ceil(0.7 * len(candidates))
        common = {gram for gram, n in seen.items() if n >= limit} - question_grams

    ignored = common | question_grams
    for d in docs:
        own = list(d["words"])
        for i, gram in enumerate(ngrams(d["words"], k)):
            if gram in ignored:
                own[i:i + k] = [None] * k
        d["own"] = own
        d["own_count"] = sum(w is not None for w in own)
    return bool(common)


def _filter(docs, min_words):
    """Split documents into those that can be judged and those that cannot."""
    usable, set_aside, twins = [], [], {}
    for d in docs:
        if min_words <= d["own_count"] and len(d["words"]) <= MAX_WORDS:
            usable.append(d)
            continue
        if not d["words"]:
            reason = "Empty file (or a scanned image with no text)"
        elif len(d["words"]) > MAX_WORDS:
            reason = f"Longer than {MAX_WORDS} words; split it into smaller files"
        else:
            reason = (f"Only {d['own_count']} words of its own (minimum {min_words}); "
                      "too short to judge fairly")
            twins.setdefault(tuple(d["words"]), []).append(d["name"])
        set_aside.append({"name": d["name"], "reason": reason})
    identical = [names for names in twins.values() if len(names) > 1]
    return usable, set_aside, identical


def _span(doc, first, last):
    """Character positions of words first..last, so the page can highlight them."""
    return [doc["tokens"][first][1], doc["tokens"][last][2]]


def _new_words(sentences, used):
    """Words in reworded sentences that were not already counted as exact copies."""
    return sum(1 for s in sentences for i in range(s[0], s[1] + 1) if i not in used)


def _compare_pair(a, b, k):
    # Quick check: if no phrase is shared, there is nothing to stretch.
    passages = [] if a["grams"].isdisjoint(b["grams"]) else find_passages(a["own"], b["own"], k)
    matched = sum(p[2] for p in passages)
    used_a = {m for i, _, n in passages for m in range(i, i + n)}
    used_b = {m for _, j, n in passages for m in range(j, j + n)}
    reworded = find_reworded(a["sentences"], b["sentences"], used_a, used_b)

    share_a = round(100 * matched / a["own_count"])
    share_b = round(100 * matched / b["own_count"])
    reworded_share = max(
        round(100 * _new_words([s[0] for s in reworded], used_a) / a["own_count"]),
        round(100 * _new_words([s[1] for s in reworded], used_b) / b["own_count"]))
    return {
        "a": a["name"], "b": b["name"],
        "score": max(share_a, share_b), "share_a": share_a, "share_b": share_b,
        "reworded": reworded_share,
        "matched_words": matched,
        "longest": max((p[2] for p in passages), default=0),
        "passages": [{"a": _span(a, i, i + n - 1), "b": _span(b, j, j + n - 1)}
                     for i, j, n in passages],
        "reworded_passages": [{"a": _span(a, x[0], x[1]), "b": _span(b, y[0], y[1])}
                              for x, y in reworded],
    }


def _disguise_warnings(docs):
    warnings = []
    for d in docs:
        tricks = []
        if d["hidden"]:
            tricks.append(f"{d['hidden']} place(s) with invisible characters inside words")
        if d["disguised"]:
            tricks.append(f"{d['disguised']} word(s) using look-alike letters from another alphabet")
        if tricks:
            warnings.append({"name": d["name"], "detail": " and ".join(tricks)})
    return warnings


def analyze(files, settings=None, skipped=None):
    """files: list of (name, raw text). Returns a plain dictionary report."""
    settings = settings or {}
    skipped = skipped or []
    k = _setting(settings, "phrase_length", 3, 12)
    min_words = max(_setting(settings, "min_words", 1, 1000), k)
    question = [t[0] for t in tokenize(clean(str(settings.get("question", "")))[0])]

    docs = _load(files)
    common_ignored = _mark_ignored(docs, k, min_words, bool(settings.get("ignore_common", True)),
                                   set(ngrams(question, k)))
    usable, set_aside, identical_short = _filter(docs, min_words)

    for d in usable:
        d["grams"] = {g for g in ngrams(d["own"], k) if None not in g}
        d["sentences"] = prepare(split_sentences(d["text"], d["tokens"]), d["own"])

    vectors = tfidf_vectors([d["own"] for d in usable])
    pairs = []
    for (x, a), (y, b) in combinations(enumerate(usable), 2):
        pair = _compare_pair(a, b, k)
        pair["vocabulary"] = round(100 * cosine(vectors[x], vectors[y]))
        pair["level"] = level_of(pair["score"], pair["longest"], pair["reworded"])
        pair["explanation"] = _explain(pair, k)
        pairs.append(pair)
    # Rewording is weaker evidence than exact copying, so it counts half.
    pairs.sort(key=lambda p: (-(p["score"] + p["reworded"] / 2), -p["matched_words"],
                              -p["vocabulary"], p["a"], p["b"]))

    return {
        "total_files": len(docs) + len(skipped),
        "compared": len(usable),
        "files": [d["name"] for d in usable],
        "pairs": pairs,
        "groups": _groups(pairs),
        "set_aside": set_aside,
        "identical_short": identical_short,
        "skipped": skipped,
        "disguise_warnings": _disguise_warnings(docs),
        "common_ignored": common_ignored,
        "texts": {d["name"]: d["text"] for d in usable},
    }
