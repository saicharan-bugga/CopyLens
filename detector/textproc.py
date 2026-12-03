"""Step 2: clean the text, undo cheating tricks, and split it into words."""
import re
import unicodedata

# Invisible characters that can be hidden inside a word to break matching.
HIDDEN_IN_WORD = re.compile(r"(?<=[A-Za-z])[​‌‍⁠﻿­]+(?=[A-Za-z])")

# Letters from other alphabets that look exactly like English letters.
LOOKALIKES = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c",
    "х": "x", "у": "y", "і": "i", "ѕ": "s", "ј": "j",
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M",
    "Н": "H", "О": "O", "Р": "P", "С": "C", "Т": "T",
    "Х": "X", "ο": "o", "Α": "A", "Β": "B", "Ε": "E",
    "Ο": "O", "ι": "i", "ν": "v",
})

LATIN = re.compile(r"[A-Za-z]")


def clean(text):
    """Return (cleaned text, hidden character count, disguised word count)."""
    text = unicodedata.normalize("NFKC", text.replace("\r\n", "\n")).replace("﻿", "")
    # Joiners are normal in Indian scripts, so only those between English letters count.
    # A soft hyphen is normal in PDF and Word text, so it is removed but not reported.
    hidden = sum(1 for m in HIDDEN_IN_WORD.finditer(text) if m.group().strip("­"))
    text = HIDDEN_IN_WORD.sub("", text)
    disguised = 0

    def fix(match):
        nonlocal disguised
        word = match.group()
        swapped = word.translate(LOOKALIKES)
        # Only a word that MIXES English letters with look-alikes is suspicious.
        # A genuine Russian or Greek word is left untouched.
        if swapped != word and LATIN.search(word):
            disguised += 1
            return swapped
        return word

    return re.sub(r"\S+", fix, text), hidden, disguised


def tokenize(text):
    """Split into words and remember where each word sits in the text.

    Returns a list of (word, start, end). Case and punctuation are ignored,
    so "Hello," and "hello" are the same word.
    """
    tokens = []
    for match in re.finditer(r"\S+", text):
        # Keep letters (L), vowel marks (M) and numbers (N) of any language.
        word = "".join(ch for ch in match.group().casefold()
                       if unicodedata.category(ch)[0] in "LMN")
        if word:
            tokens.append((word, match.start(), match.end()))
    return tokens


def ngrams(words, k):
    """All runs of k neighbouring words: [(w0..wk-1), (w1..wk), ...]."""
    return [tuple(words[i:i + k]) for i in range(len(words) - k + 1)]
