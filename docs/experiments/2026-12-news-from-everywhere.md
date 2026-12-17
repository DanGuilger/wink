# Can Wink read the whole world?

2026-12-17 · Answer: yes, for technology, in 9 languages and 30 countries.

## The sites

165 more public feeds were tried, from Spain to Japan. Left out: the 31 that refused
or did not answer, the ones that stopped publishing, those about everything and
not only technology, and one of 12 MB. Together with the 67 there were, 161 stayed:

| Language | Sites |
|---|---|
| English | 81, of which 41 in the United States |
| Portuguese | 21 |
| Spanish | 15 |
| French | 14 |
| German | 12 |
| Japanese | 7 |
| Chinese | 5 |
| Italian | 4 |
| Korean | 2 |

## Does the same story meet across languages?

3,077 stories of two days, with 18 marked by hand through names in their titles.

| | Before | After |
|---|---|---|
| Reports of a marked story that ended in its topic | 78% | 80% |
| Stories in that topic that were really marked | 68% | 70% |
| Japanese, Korean and Chinese stories with company | 52 of 370 | 127 of 364 |
| Time | 0.4 s | 0.5 s |

What changed:

- Japanese and Chinese have no spaces, so "Googleの防御AI" used to be one word. Scripts
  are now told apart, and where words cannot be, every pair of characters counts.
- The best known names, like 微軟 for Microsoft, are read as English writes them.
- Each language has its own list of words too common to matter.
- A topic of 16 stories or more is looked at again on its own, where the name they all
  share no longer counts. "Muse" was 39 stories about four different things.

The values were chosen on these same stories, so expect less on other days.

## Does the model tell a foreign story right?

Both models told Spanish, French and German stories in plain English, the small one
included. What was in the way was the check for made-up names, which refused every translation:
"Imposto de Renda" has no "Income" in it. A capitalized word is now accepted in a
translated story when the English news of the day mostly write it without a capital.
"Income" passes, "Google" does not. Countries pass too, and so do numbers written the way
each place writes them: 8,5 in Spain and 85億 in Japan.

Stories told only in Japanese, Chinese or Korean are harder, being full of names in
another alphabet. Out of 12, the large model got 6 through the check and the small one
10. The check is right to stop what it stops: the large
model read one Japanese name as "Furuhata" and then as "Kobahta". So Asia also reaches the
reader through a dozen of its sites in English.

## What still goes wrong

- The same story sometimes stays apart in two languages, and is told twice. The Google
  settlement over schools was in one topic of 17 sites and in another of 5.
- A site that only writes "o governo" needs its country next to it, or the small model
  does not say which government.
- Names in another alphabet need a source that writes them in ours.
