"""Step 3: the comparison algorithms."""
import math
from collections import Counter

from .textproc import ngrams

MAX_REPEATS = 50  # stops highly repetitive files from slowing matching down


def find_passages(a, b, k):
    """Find shared passages of at least k words between word lists a and b.

    Returns a list of (start_in_a, start_in_b, length). A word is used in
    at most one passage, so it is never counted twice.

    A None in either list marks an ignored word (the assignment question,
    or text that nearly everyone has). Passages never include it.
    """
    index = {}  # phrase of k words -> positions where it appears in b
    for j, gram in enumerate(ngrams(b, k)):
        if None not in gram:
            index.setdefault(gram, []).append(j)

    # 1. Find every match and stretch it as far as the words stay equal.
    matches = []
    for i, gram in enumerate(ngrams(a, k)):
        for j in index.get(gram, [])[:MAX_REPEATS]:
            if i and j and a[i - 1] is not None and a[i - 1] == b[j - 1]:
                continue  # already part of a match that started earlier
            length = k
            while (i + length < len(a) and j + length < len(b)
                   and a[i + length] is not None
                   and a[i + length] == b[j + length]):
                length += 1
            matches.append((i, j, length))

    # 2. Keep the longest matches first, skipping words already used.
    matches.sort(key=lambda m: (-m[2], m[0], m[1]))
    used_a, used_b = [False] * len(a), [False] * len(b)
    passages = []
    for i, j, length in matches:
        start = 0
        for n in range(length + 1):
            if n == length or used_a[i + n] or used_b[j + n]:
                if n - start >= k:
                    passages.append((i + start, j + start, n - start))
                    for m in range(start, n):
                        used_a[i + m] = used_b[j + m] = True
                start = n + 1
    return sorted(passages)


def tfidf_vectors(documents):
    """Give every word a weight: frequent here but rare elsewhere = important."""
    counts = [Counter(w for w in words if w is not None) for words in documents]
    appears_in = Counter()
    for count in counts:
        appears_in.update(count.keys())
    total = len(documents)
    return [
        {w: (1 + math.log(n)) * (math.log((1 + total) / (1 + appears_in[w])) + 1)
         for w, n in count.items()}
        for count in counts
    ]


def cosine(u, v):
    """Angle between two word-weight vectors: 1 = same vocabulary, 0 = nothing shared."""
    dot = sum(weight * v.get(word, 0) for word, weight in u.items())
    size = math.sqrt(sum(x * x for x in u.values())) * math.sqrt(sum(x * x for x in v.values()))
    return min(1.0, dot / size) if size else 0.0
