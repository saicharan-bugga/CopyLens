"""Step 3b: find sentences that were reworded rather than copied exactly.

Changing every few words defeats exact phrase matching, but the sentence still
gives itself away in one of two ways:
  1. most of its important words are the same (even if moved around), or
  2. most of its words are the same AND in the same order.
"""
from difflib import SequenceMatcher

# Very common English words: sharing them says nothing about copying.
STOPWORDS = frozenset("""a about after all also am an and any are as at be because been but by can
could did do does each for from had has have he her his how i if in into is it its just may me more
most my no not of on or our out over she so some such than that the their them then there these they
this those to too up us very was we were what when where which while who why will with would you
your""".split())

MIN_CONTENT_WORDS = 5   # shorter sentences are too easy to match by chance
MIN_SHARED = 4
WORD_OVERLAP = 0.5      # rule 1: half of the combined important words are shared
SAME_ORDER = 0.6        # rule 2: 60% of the words line up in the same order
MIN_SHARED_FOR_ORDER = 3
MAX_ALREADY_MATCHED = 0.5  # a sentence mostly copied exactly is not judged again
ENDINGS = ("ing", "ed", "es", "s")


def stem(word):
    """Cut common English endings, so "warms", "warmed" and "warming" all match."""
    for ending in ENDINGS:
        if word.endswith(ending) and len(word) - len(ending) >= 3 and not word.endswith("ss"):
            word = word[:-len(ending)]
            break
    return word[:-1] if len(word) > 3 and word.endswith("e") else word


def split_sentences(text, tokens):
    """Group word positions into sentences. Returns a list of (first, last) positions."""
    sentences, first = [], 0
    for i, (_, start, end) in enumerate(tokens):
        ends_here = text[start:end].rstrip("\"')]”’").endswith((".", "!", "?", "।"))
        blank_line_next = i + 1 < len(tokens) and text[end:tokens[i + 1][1]].count("\n") >= 2
        if ends_here or blank_line_next or i == len(tokens) - 1:
            sentences.append((first, i))
            first = i + 1
    return sentences


def prepare(sentences, own):
    """Keep sentences worth comparing. own has None for ignored words."""
    result = []
    for first, last in sentences:
        words = own[first:last + 1]
        if None in words:
            continue
        content = frozenset(stem(w) for w in words if w not in STOPWORDS)
        if len(content) >= MIN_CONTENT_WORDS:
            result.append((first, last, content, tuple(stem(w) for w in words)))
    return result


def find_reworded(a, b, used_a, used_b):
    """Pair up similar sentences that are not already mostly exact copies.

    a and b come from prepare(); used_a and used_b are the word positions
    already highlighted as exact copies. Returns (sentence_a, sentence_b) pairs.
    """
    def free(sentences, used):
        return [s for s in sentences
                if sum(i in used for i in range(s[0], s[1] + 1)) <= MAX_ALREADY_MATCHED * (s[1] - s[0] + 1)]

    a, b = free(a, used_a), free(b, used_b)
    by_word = {}  # important word -> sentences of b containing it
    for j, (_, _, content, _) in enumerate(b):
        for word in content:
            by_word.setdefault(word, []).append(j)

    candidates = []
    for i, (_, _, content, words) in enumerate(a):
        shared = {}
        for word in content:
            for j in by_word.get(word, ()):
                shared[j] = shared.get(j, 0) + 1
        for j, count in shared.items():
            if count < MIN_SHARED_FOR_ORDER:
                continue
            overlap = count / (len(content) + len(b[j][2]) - count)  # Jaccard
            order = SequenceMatcher(None, words, b[j][3], autojunk=False).ratio()
            if (count >= MIN_SHARED and overlap >= WORD_OVERLAP) or order >= SAME_ORDER:
                candidates.append((max(overlap, order), i, j))

    # Best matches first; each sentence is used once.
    candidates.sort(key=lambda c: (-c[0], c[1], c[2]))
    taken_a, taken_b, found = set(), set(), []
    for _, i, j in candidates:
        if i not in taken_a and j not in taken_b:
            taken_a.add(i)
            taken_b.add(j)
            found.append((a[i], b[j]))
    return sorted(found, key=lambda pair: pair[0][0])
