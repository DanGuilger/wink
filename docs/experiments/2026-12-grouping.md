# Can reports of the same story be grouped without a model?

2026-12-16 · Answer: well enough for block 1.

## How it was done

- 1,349 real stories from 67 technology sites, from two and a half days, in English
  and Portuguese.
- Eight big stories of those days were marked by hand, by matching their titles.
- A story belongs with others when they share the rare words of the day. Names and
  numbers count the most, because they survive translation.

## What came out

| | |
|---|---|
| Reports of a marked story that ended in its topic | 84% |
| Stories in that topic that were really marked | 85% |
| Time for all 1,349 | 0.14 s |

The second number is lower than it should be: most of the unmarked ones do tell the
same story with other words. The values in `topics.py` were chosen on these same
stories, so expect a little less on other days. Block 2 measures it properly.

## What still goes wrong

- Everything about one product update lands in one topic: 28 stories about iOS 27.3.
- Two stories about the same product on the same day can be mixed.
- Sometimes the two languages stay apart.
