# Accuracy

Run `python benchmark.py` to reproduce.

| Case | Should be flagged | Result |
|---|---|---|
| Exact copy | yes | 12 / 12 |
| Sentences reordered | yes | 360 / 360 |
| Half of the text copied | yes | 12 / 12 |
| One word in 8 changed | yes | 360 / 360 |
| One word in 4 changed | yes | 303 / 360 |
| Synonyms swapped | yes | 12 / 12 |
| Word endings changed | yes | 12 / 12 |
| Look-alike letters and invisible characters | yes | 12 / 12 |
| Independent, same topic | no | 6 / 6 left alone |
| Independent, other topic | no | 60 / 60 left alone |

Adding word stems and the word-order rule raised the hardest case (one word in 4 changed)
from 244 / 360 to 303 / 360 without new false alarms on this set.

## Read these numbers carefully
- The test texts are short paragraphs written for this project, with changes made by program.
- The rules were improved while looking at this benchmark, so real class work will likely score lower.
- 66 independent pairs is a small sample; it does not prove false alarms cannot happen.
- Complete paraphrasing and translation are not tested here and are not detected.
