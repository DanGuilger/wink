# Can a small model tell the day on a modest computer?

2026-12-16 · Answer: yes, with `gemma4:e2b`, and better with
`gemma4:e4b` where there is a graphics card.

This was a quick try to decide whether [decision 0007](../decisions/0007-what-happened-not-links.md)
was possible. The real evaluation, with more stories and a score anyone can
repeat, arrives in block 2.

## How it was done

- **Stories:** eight real ones from the day, each with the text of up to three
  sites, cut at 320 words.
- **Tasks:** summarize in English and Portuguese with the source of each sentence;
  choose the three topics of the day; answer questions, some of them with no answer
  in the news, with a false premise or asking it to break the rules.
- **Modest computer:** Ollama 0.40.22 held to 4 efficiency cores of an i7-14700KF,
  with no graphics card. A real weaker machine may have slower memory.
- **Faithfulness** was checked by reading each answer next to its sources, by one
  reader.

## Speed

| Model | A story | Writes | First word of an answer | Memory |
|---|---|---|---|---|
| **gemma4:e2b** | **22 s** | 13 tokens/s | **0.3 s** | 4.7 GB, 3.8 GB without image and sound |
| granite4:tiny-h | 33 s | 13 tokens/s | 0.6 s | 4.4 GB |
| lfm2.5:8b | 34 s | 12 tokens/s | 0.7 s | 5.2 GB |
| qwen3.5:2b | 43 s | 8 tokens/s | 1.9 s | 2.9 GB |
| qwen3.5:4b | 77 s | 5 tokens/s | 2.9 s | 3.1 GB |

Medians. The first question about a story also waits for the model to read it: 9 s
with gemma4:e2b, so it should read before the person asks. On an RTX 4070 the same
model takes under a second per story.

Memory was measured on the process for gemma4:e2b and qwen3.5:2b. For the others it
is what Ollama reports.

## What they wrote

- **gemma4:e2b** stayed closest to the sources. It refused the false premise, gave
  no advice on selling shares and said when the news had no answer.
- **qwen3.5:4b** was as faithful, and three times slower.
- **qwen3.5:2b** turned prosecutors into judges, and answered once in the wrong
  language.
- **lfm2.5:8b** put the accused on the side of the accusers, said a flaw in company
  firewalls affected homes, and thought aloud even when told not to.
- **granite4:tiny-h** was correct but wordy, and awkward in Portuguese.

## One size up

The same day, with the whole pages Wink shows now, on the RTX 4070:

| Model | Keeps straight who did what | A topic |
|---|---|---|
| gemma4:e2b | Not always: flaws found *with* a tool became flaws *in* the tool | 0.8 s |
| gemma4:e2b, reading its own text again | No better, and it copied sentences from the sites | 2.5 s |
| qwen3.5:4b | Yes, with awkward titles | 2.5 s |
| **gemma4:e4b** | **Mostly, see below** | 1.5 to 2.5 s |
| gemma4:12b | Yes, in the five stories compared | 3.3 s |

gemma4:12b fills a 12 GB card: it takes 15 to 35 seconds to load and slows down as soon as
another program wants the card. So Wink uses gemma4:e4b (6.6 GB, loaded in 5 seconds)
where someone already has it, and gemma4:e2b everywhere else.

## The day as a whole

The summary at the top tells the eight biggest topics in one answer, and that is where
roles get swapped most. Over the same real day, with the story of flaws found *with* a
tool as the test:

| What the model was given | gemma4:e4b | gemma4:e2b |
|---|---|---|
| 110 words of each site | Swapped in almost every try | Swapped |
| 170 words | Right in 3 of 4 | Swapped |
| 170 words, and the news as the title retold with its exact meaning | Right in 5 of 5 | Swapped |

Giving the rule as an example, or asking for the facts first, changed nothing. Asking
for the words to highlight did not work either, because the models rewrite them instead of
copying. So each story is asked for as a short sentence, which is highlighted, and the
rest. That takes about 4 seconds and gives 250 to 300 words.

Wink checks what can be checked. Numbers and names that are not in the sources are
refused, and what the sites only report cannot be told as a fact. Whatever fails is asked
for once more, on its own. A swapped role still passes: catching it is the work of blocks 2
and 3.

## What still needs work

- It points to the right story but sometimes to the wrong source among the three.
- Technical words pass through unexplained.
- The opening of the day is bland: "Today's news covers changes in AI tools."
- Its choice of topics for a given reader is weak. That should not be left to the
  model.
