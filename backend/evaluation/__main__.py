"""Gives Wink its scores. Run with `pnpm evaluate`.

Needs Ollama with the model that writes. The score of the texts also needs the judge.
"""

import argparse
import asyncio
import json
from collections.abc import Sequence
from pathlib import Path

from evaluation.choice import Choice, choose, golden_days, score
from evaluation.faithfulness import assignments, judge, tell
from evaluation.taste import learn
from wink.news import model
from wink.news.day import FIRST_PAGE
from wink.news.kinds import KINDS
from wink.news.model import Model

JUDGE = "gemma4:12b"
# The texts belong to the sites, so they stay on this computer.
TEXTS = Path(__file__).parent / "texts" / "texts.json"
SHOWN = 10  # sentences in the list of what went wrong


async def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="pnpm evaluate", description=__doc__)
    parser.add_argument("--model", help="the model that writes: by default, the best one here")
    parser.add_argument("--judge", default=JUDGE, help="the model that checks the sentences")
    parser.add_argument(
        "--only", choices=("choice", "taste", "texts"), help="one of the scores"
    )
    args = parser.parse_args(arguments)
    texts: dict[str, dict[str, str]] = {}
    if TEXTS.is_file():
        texts = json.loads(TEXTS.read_text(encoding="utf-8"))
    here = await model.find()
    writer = Model(args.model) if args.model else here[0] if here else None
    if args.only in (None, "choice"):
        await _choice(writer, texts)
    if args.only in (None, "taste") and writer:
        await _taste(writer, texts)
    if args.only in (None, "texts"):
        if writer is None:
            print("\nThe score of the texts needs Ollama and a model that writes.")
        else:
            await _texts(writer, Model(args.judge), texts)


async def _choice(writer: Model | None, texts: dict[str, dict[str, str]]) -> None:
    print("\nChoice: is what mattered in the summary of the day?")
    known = _known(texts)
    print("From titles and texts." if known else "From titles only, so a little lower.")
    for sorter in (None, writer) if writer else (None,):
        how = f"sorted by {len(KINDS)} kinds with {sorter.name}" if sorter else "by sites alone"
        print(f"\n  {how}")
        for golden in golden_days():
            print(
                f"  {golden.name}  {_tell(score(golden, await choose(golden, known, sorter)))}"
            )


def _known(texts: dict[str, dict[str, str]]) -> dict[str, tuple[str, str]]:
    return {link: (t["summary"], t["body"]) for link, t in texts.items() if "body" in t}


async def _taste(writer: Model, texts: dict[str, dict[str, str]]) -> None:
    print("\nTaste: do the answers of one day change the next?")
    for one in await learn(golden_days(), _known(texts), writer):
        print(
            f"  likes {one.reader:<24} {one.before} to {one.after} of {FIRST_PAGE} on the first"
            f" page, and {one.covered:.0%} of what mattered to everyone"
        )


def _tell(choice: Choice) -> str:
    line = (
        f"{choice.covered:>4.0%} of what mattered   {choice.repeated} told twice"
        f"   {choice.pure:>4.0%} of the stories in the right topic"
    )
    return line + "".join(f"\n{' ' * 14}missed: {what}" for what in choice.missed)


async def _texts(writer: Model, checker: Model, texts: dict[str, dict[str, str]]) -> None:
    print(f"\nTexts: is every sentence of {writer.name} in its sources? {checker.name} checks.")
    topics = await assignments(texts)
    TEXTS.parent.mkdir(exist_ok=True)
    TEXTS.write_text(json.dumps(texts, ensure_ascii=False), encoding="utf-8")
    said = await tell(writer, topics, texts)
    verdicts = await judge(checker, topics, said)
    wrong = [(s, why) for s, (right, why) in zip(said, verdicts, strict=True) if not right]
    pages = len({(s.day, s.event) for s in said if s.place == "page"})
    print(f"  {1 - len(wrong) / len(said):.1%} of {len(said)} sentences")
    print(f"  {pages} of {len(topics)} topics told. The others stay in the words of the sites")
    for sentence, why in wrong[:SHOWN]:
        print(f"\n  {sentence.text}\n    The sources: {why}")


if __name__ == "__main__":
    asyncio.run(main())
