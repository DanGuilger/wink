"""What Wink remembers, in one file on this computer."""

import json
import sqlite3
import threading
from collections.abc import Mapping, Sequence
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

from wink.news.feeds import Reading
from wink.news.kinds import Sorted
from wink.news.story import Story
from wink.news.taste import Lesson

KEEP = timedelta(days=7)
SILENT_AFTER = 3  # failures in a row, or it could be one bad moment after days closed
# Of the tables and of the way Wink tells the day. Whatever an older one left is fetched and
# told again, except for what the reader said.
VERSION = 5
TABLES = """
CREATE TABLE IF NOT EXISTS story (
    link TEXT PRIMARY KEY, source TEXT NOT NULL, language TEXT NOT NULL,
    title TEXT NOT NULL, summary TEXT NOT NULL, published TEXT NOT NULL, body TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS story_published ON story (published);
CREATE TABLE IF NOT EXISTS source (
    id TEXT PRIMARY KEY, etag TEXT NOT NULL, modified TEXT NOT NULL,
    answered TEXT, problem TEXT NOT NULL, failures INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS writing (
    topic TEXT PRIMARY KEY, sites INTEGER NOT NULL, written TEXT NOT NULL, text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sorting (
    topic TEXT PRIMARY KEY, kind TEXT NOT NULL, subject TEXT NOT NULL, written TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS lesson (
    topic TEXT PRIMARY KEY, interested INTEGER NOT NULL, said TEXT NOT NULL,
    traits TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS correction (trait TEXT PRIMARY KEY, level INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS repeat (
    topic TEXT PRIMARY KEY, first TEXT NOT NULL, written TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS choice (name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS interest (
    link TEXT PRIMARY KEY, interested INTEGER NOT NULL, said TEXT NOT NULL
);
"""


class Store:
    def __init__(self, path: Path | str) -> None:
        if isinstance(path, Path):
            path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._base = sqlite3.connect(path, check_same_thread=False)
        ((version,),) = self._base.execute("PRAGMA user_version")
        if version != VERSION:
            for table in ("story", "source", "writing", "kind", "sorting", "repeat"):
                self._base.execute(f"DROP TABLE IF EXISTS {table}")
        self._base.executescript(f"{TABLES}; PRAGMA user_version = {VERSION}")

    def close(self) -> None:
        self._base.close()

    def keep(self, reading: Reading) -> None:
        now = datetime.now(UTC)
        failures = "failures + 1" if reading.problem else "0"
        answered = None if reading.problem else now.isoformat()
        with self._lock, self._base as base:
            base.executemany(
                "INSERT INTO story VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (link) DO UPDATE"
                " SET title = excluded.title, summary = excluded.summary, body = excluded.body",
                [
                    (
                        s.link,
                        s.source,
                        s.language,
                        s.title,
                        s.summary,
                        s.published.isoformat(),
                        s.body,
                    )
                    for s in reading.stories
                    if s.published > now - KEEP
                ],
            )
            base.execute(
                "INSERT INTO source VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (id) DO UPDATE SET"
                " etag = excluded.etag, modified = excluded.modified,"
                " answered = coalesce(excluded.answered, answered),"
                f" problem = excluded.problem, failures = {failures}",
                (
                    reading.source.id,
                    *reading.stamp,
                    answered,
                    reading.problem,
                    int(bool(reading.problem)),
                ),
            )

    def forget_old(self) -> None:
        limit = (datetime.now(UTC) - KEEP).isoformat()
        with self._lock, self._base as base:
            base.execute("DELETE FROM story WHERE published < ?", (limit,))
            base.execute("DELETE FROM writing WHERE written < ?", (limit,))
            base.execute("DELETE FROM sorting WHERE written < ?", (limit,))
            base.execute("DELETE FROM repeat WHERE written < ?", (limit,))

    def stamps(self) -> dict[str, tuple[str, str]]:
        return {
            id_: (etag, changed)
            for id_, etag, changed in self._all("SELECT id, etag, modified FROM source")
        }

    def last_answer(self) -> datetime | None:
        """When a site last had something to say."""
        ((latest,),) = self._all("SELECT max(answered) FROM source")
        return datetime.fromisoformat(latest) if latest else None

    def silent(self, since: datetime) -> list[str]:
        """The sites that failed again and again and have said nothing after `since`."""
        rows = self._all(
            f"SELECT id FROM source WHERE failures >= {SILENT_AFTER}"
            " AND coalesce(answered, '') < ? ORDER BY id",
            (since.isoformat(),),
        )
        return [id_ for (id_,) in rows]

    def stories(self, since: datetime) -> list[Story]:
        rows = self._all(
            "SELECT link, source, language, title, summary, published, body FROM story"
            " WHERE published >= ? ORDER BY published",
            (since.isoformat(),),
        )
        return [
            Story(link, source, language, title, summary, datetime.fromisoformat(when), body)
            for link, source, language, title, summary, when, body in rows
        ]

    def interests(self) -> dict[str, bool]:
        return {
            link: bool(said)
            for link, said in self._all("SELECT link, interested FROM interest")
        }

    def say(self, interests: Mapping[str, bool | None]) -> None:
        """Remember what the reader said about each story. None forgets it."""
        now = datetime.now(UTC).isoformat()
        with self._lock, self._base as base:
            for link, interested in interests.items():
                if interested is None:
                    base.execute("DELETE FROM interest WHERE link = ?", (link,))
                else:
                    base.execute(
                        "INSERT OR REPLACE INTO interest VALUES (?, ?, ?)",
                        (link, interested, now),
                    )

    def choice(self, name: str) -> str | None:
        """What the reader decided about Wink itself, or what they were already told."""
        for (value,) in self._all("SELECT value FROM choice WHERE name = ?", (name,)):
            return value
        return None

    def choose(self, name: str, value: str) -> None:
        with self._lock, self._base as base:
            base.execute("INSERT OR REPLACE INTO choice VALUES (?, ?)", (name, value))

    def sortings(self) -> dict[str, Sorted]:
        """What each topic is, as far as it is known."""
        rows = self._all("SELECT topic, kind, subject FROM sorting")
        return {topic: Sorted(kind, subject) for topic, kind, subject in rows}

    def keep_sortings(self, found: Mapping[str, Sorted]) -> None:
        now = datetime.now(UTC).isoformat()
        with self._lock, self._base as base:
            base.executemany(
                "INSERT OR REPLACE INTO sorting VALUES (?, ?, ?, ?)",
                [(topic, one.kind, one.subject, now) for topic, one in found.items()],
            )

    def lessons(self) -> list[Lesson]:
        """Every answer of the reader, with what the topic was like. They are kept for good."""
        rows = self._all("SELECT interested, said, traits FROM lesson ORDER BY said")
        return [
            Lesson(bool(interested), datetime.fromisoformat(said), tuple(json.loads(traits)))
            for interested, said, traits in rows
        ]

    def learn(self, topic: str, interested: bool | None, traits: Sequence[str]) -> None:
        """None takes the answer back."""
        now = datetime.now(UTC).isoformat()
        with self._lock, self._base as base:
            if interested is None:
                base.execute("DELETE FROM lesson WHERE topic = ?", (topic,))
            else:
                base.execute(
                    "INSERT OR REPLACE INTO lesson VALUES (?, ?, ?, ?)",
                    (topic, interested, now, json.dumps(traits)),
                )

    def corrections(self) -> dict[str, int]:
        """What the reader said about their own taste: more of it (1), as usual, or less."""
        return {
            trait: int(level)
            for trait, level in self._all("SELECT trait, level FROM correction")
        }

    def correct(self, trait: str, level: int | None) -> None:
        with self._lock, self._base as base:
            if level is None:
                base.execute("DELETE FROM correction WHERE trait = ?", (trait,))
            else:
                base.execute("INSERT OR REPLACE INTO correction VALUES (?, ?)", (trait, level))

    def forget_taste(self) -> None:
        with self._lock, self._base as base:
            base.execute("DELETE FROM lesson")
            base.execute("DELETE FROM correction")

    def repeats(self) -> dict[str, str]:
        """Topics that tell the same as another one, which was told first."""
        return {topic: first for topic, first in self._all("SELECT topic, first FROM repeat")}

    def keep_repeat(self, topic: str, first: str) -> None:
        now = datetime.now(UTC).isoformat()
        with self._lock, self._base as base:
            base.execute("INSERT OR REPLACE INTO repeat VALUES (?, ?, ?)", (topic, first, now))

    def writings(self) -> dict[str, tuple[int, str]]:
        """What Wink already told, by topic: how many sites there were, and the text."""
        rows = self._all("SELECT topic, sites, text FROM writing")
        return {topic: (int(sites), text) for topic, sites, text in rows}

    def keep_writing(self, topic: str, sites: int, text: str) -> None:
        now = datetime.now(UTC).isoformat()
        with self._lock, self._base as base:
            base.execute(
                "INSERT OR REPLACE INTO writing VALUES (?, ?, ?, ?)", (topic, sites, now, text)
            )

    def _all(self, query: str, values: tuple[str, ...] = ()) -> list[tuple[str, ...]]:
        with self._lock, closing(self._base.execute(query, values)) as rows:
            return rows.fetchall()
