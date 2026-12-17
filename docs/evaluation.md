# How good is Wink?

Three things, measured on real news. Anyone can repeat them with `pnpm evaluate`.

| 2026-12-17 | gemma4:e4b | gemma4:e2b |
|---|---|---|
| What mattered that is in the summary, on two days | 88% and 83% | 79% and 83% |
| Sentences that are in their sources | 97.3%, from 95.8 to 98.0% in 8 runs | 97%, in 2 runs |

## Does it choose well?

**The golden days** are 15 and 16 December 2026: every title Wink read (1,377 and 2,668)
and the events marked in them, with a weight. Claude, the AI agent that helps build Wink,
marked them by reading the titles, before seeing any score, and they wait for the maintainer's
review. 3 is for what changes
something for many people, or is a major legal, security or industry event. 2 is worth
knowing, 1 can wait, and 0 does not belong.

The score is the weight of the eight topics in the summary, against the best eight there
were.

| | 15 December | 16 December |
|---|---|---|
| By how many sites tell it, as in `0.1` | 58% | 65% |
| Newspapers count more than fan sites | 58 to 67% | 52 to 70% |
| **The model says the kind, a rule says how much it matters** | **88%** | **83%** |

How popular a story is says little about how much it matters: the beta of a phone's system
was on more sites than the European Union approving assisted driving. Weighing the sites
helped one day and hurt the other. Asking only which kind of news each topic is (a law, an
attack, a small update, a rumor) helped both days, with both models. It takes 4 seconds
for 40 topics, once for each.

## Is it faithful?

Wink tells 33 topics from fixed sites, 11 of them from sites in French, Spanish, German or Portuguese, and
**another model reads every sentence next to its sources**.

The judge is gemma4:12b. It was tried on 138 sentences that Claude had read next to
their sources and found right, and 39 written wrong on purpose, most with the roles swapped: no
false alarm, and all 39 caught. On real text it is stricter than that, so about half
of what it refuses is arguable.

Then Wink was made to **read its own text again** before showing it:

| | Before | After |
|---|---|---|
| gemma4:e4b, everything | 96.6% | 97.6% |
| gemma4:e4b, the summary | 91.4% | 96.2% |
| gemma4:e2b, everything | 96.8% | 96.9% |

The small model misses the mistakes it makes: of 30 real ones it saw 6, and gemma4:e4b 14.
So only gemma4:e4b does it. Whatever it doubts is told again, and left out if it stays
wrong.

## Does it learn?

Made-up readers see the first page of 15 December, say yes to what they like and no to the
rest, and the 16th is put in order for them.

| Who likes | What they like on the first page, before and after | What mattered to everyone |
|---|---|---|
| Security | 1 to 2 of 8 | 83% |
| Computers | 1 to 4 of 8 | 65% |
| Artificial intelligence | 5 to 7 of 8 | 70% |
| Phones and watches | 0 to 1 of 8 | 87% |

One morning of answers already shows, and the biggest news stays. Nobody real has used it
for weeks yet, which is the test that counts.

The subject of a topic, which a model tells, was right in 43 of 45 topics with gemma4:e4b and
39 of 45 with gemma4:e2b. A second subject was right half of the time, so it is not asked.

## What was tried and left out

- **Asking for amounts in digits.** "One point nine one billion euros" reads badly, but it
  came up once or twice in 300 sentences with that line and without it. In five runs the
  score went from 95.4 to 98.0%, so the line changed nothing that can be seen. The first run
  alone looked like a loss, and was reported as one.
- **Asking a model whether two topics are the same news.** It joined chips for China with a
  phone from Xiaomi. Comparing the texts once they are all in English found the repeated
  ones and nothing else. In the summary, two texts of the same news share 28% or more, and
  those of different news 14% at most. These came from three days, so the limits may move.

## What still goes wrong

- "Brazil approved a law", when the lower house only agreed to vote on it soon.
- "Flaws in Gemini Titanium", when they were found with it. Only the small model still
  says it.
- A quarter of the stories in a topic are about something close, and not the same.

## What to keep in mind

- The models never write the same twice. One run of some 300 sentences can be more than two
  points away from the next, so a change to the texts needs at least four runs of each side.
  The comparison before and after Wink read its own text again had two.
- The days were marked by an AI, with the same idea of what matters that the rule has.
  People would mark other events, and their marks are worth more.
- Two days are few, and the two are next to each other.
- The texts of the sites are not in the repository, because they are theirs. The command
  gets them again, and pages change or disappear. Without them the choice is measured from
  titles alone and comes out lower.
- Nobody whose language it is has checked the stories from French, Spanish and German.
