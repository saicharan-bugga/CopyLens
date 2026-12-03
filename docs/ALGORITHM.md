# How CopyLens decides

## 1. Preparing text
- Unicode is normalised. Look-alike letters inside English words and invisible characters are undone and reported.
- Words are compared without case or punctuation. Each word remembers its position for highlighting.
- The assignment question, and (with 5 or more files) phrases present in at least 70% of them, are ignored.
- Files with fewer than 40 words of their own are set aside and never scored.

## 2. Exact passages
Every phrase of 5 words in file B is stored in a dictionary. Each phrase of file A is looked up, and a
hit is stretched while the next words stay equal. The longest matches are kept first and no word is
used twice.

## 3. Reworded sentences
Sentences that are not already mostly (more than half) exact copies are checked. Common words are removed and endings are cut
(`warms`, `warmed`, `warming` become `warm`). Two sentences are paired if **either**:

| Rule | Condition |
|---|---|
| Same important words | at least 4 shared, and Jaccard overlap of 0.5 or more |
| Same word order | at least 3 important words shared, and sequence similarity of 0.6 or more |

## 4. Scores

| Value | Meaning |
|---|---|
| Copied % | words in exact passages / the file's own words (larger of the two files) |
| Reworded % | words in reworded sentences, not already counted as copied / the file's own words (larger of the two files) |
| Vocabulary % | TF-IDF cosine similarity; a hint only, never raises the level |
| Match strength | copied % + half of reworded %; used for ranking |

| Level | Rule |
|---|---|
| High | copied 60% or more |
| Medium | copied + reworded of 30% or more, or a run of 40+ words |
| Low | copied or reworded 10% or more |
| Minimal | anything less |

## 5. Groups
High and Medium pairs are joined with union-find. Groups of three or more are listed.
