# Accuracy

## Real student-style answers

Tested on the corpus of plagiarised short answers by Clough and Stevenson (University of Sheffield;
*Language Resources and Evaluation*, 2011), using the copy distributed with a Udacity course.
People wrote 95 short answers to five computer science questions. Each answer is labelled by how it
was written. The corpus is not included in this repository.

| How the answer was written | Flagged for review (High or Medium) |
|---|---|
| Near copy of the source | 17 / 19 |
| Light rewrite | 17 / 19 |
| Heavy rewrite | 12 / 19 |
| Written without copying the source | 0 / 38 false alarms |

- The two "near copy" misses share at most 4 words in a row with any of the five supplied sources,
  so there is nothing in the compared files for them to match.
- All 19 light rewrites and 15 of 19 heavy rewrites scored at least Low.
- Comparing the uncopied answers with each other, 4 of 124 pairs were flagged. Those pairs contain
  identical phrases, which suggests a shared outside source; a person should read them.
- Testing led to two changes: partly copied sentences are now also checked for rewording, and a pair
  is flagged from 30% copied plus reworded. Light rewrites flagged rose from 13 to 17, heavy rewrites
  from 10 to 12.
- The changes were chosen on three of the questions. On the other two, held back for checking, the
  gain was smaller: light rewrites 6 to 7 of 9, heavy rewrites unchanged at 5 of 7.

## Real documents with no copying expected

Across 2,628 pairs of package descriptions and Python module notes already installed on the test
computer, one pair was flagged High or Medium, and it does share an example. All 23 highlighted exact
passages contained the same words on both sides.

## Built-in benchmark

Run `python benchmark.py` to reproduce.

| Case | Should be flagged | Result |
|---|---|---|
| Exact copy | yes | 12 / 12 |
| Sentences reordered | yes | 360 / 360 |
| Half of the text copied | yes | 12 / 12 |
| One word in 8 changed | yes | 360 / 360 |
| One word in 4 changed | yes | 310 / 360 |
| Synonyms swapped | yes | 12 / 12 |
| Word endings changed | yes | 12 / 12 |
| Look-alike letters and invisible characters | yes | 12 / 12 |
| Independent, same topic | no | 6 / 6 left alone |
| Independent, other topic | no | 60 / 60 left alone |

## Read these numbers carefully
- The real-answer set is small and covers short computer science answers in English.
- The benchmark texts are short paragraphs written for this project and changed by program, and
  the rules were improved while looking at them.
- No test can prove that false alarms or misses will not happen.
- Heavy rewriting is often missed. Complete paraphrasing and translation are not reliably detected.
