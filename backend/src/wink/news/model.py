"""The local model, through the interface every local runtime speaks (decision 0002)."""

import json
from contextlib import suppress
from dataclasses import dataclass
from typing import Any

import httpx2

ADDRESS = "http://127.0.0.1:11434/v1"  # Ollama
# The ones chosen in docs/experiments/2026-12-small-models.md, best first. The first one
# asks for a graphics card, and the second is also the lighter one.
KNOWN = ("gemma4:e4b", "gemma4:e2b")
CAREFUL = KNOWN[:1]
PATIENCE = httpx2.Timeout(300, connect=3)


class NoAnswer(Exception):
    """The model is not there, or said something that cannot be used."""


@dataclass(frozen=True)
class Model:
    name: str
    address: str = ADDRESS
    transport: httpx2.AsyncBaseTransport | None = None

    @property
    def sees_its_mistakes(self) -> bool:
        """Whether reading its own text again finds what is wrong (docs/evaluation.md)."""
        return self.name in CAREFUL

    async def fill(
        self, system: str, request: str, form: dict[str, Any], longest: int
    ) -> dict[str, Any]:
        """Asks for an answer in the shape of `form`, a JSON schema."""
        body = {
            "model": self.name,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": request},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "answer", "strict": True, "schema": form},
            },
            "temperature": 0.3,
            "max_tokens": longest,
            "reasoning_effort": "none",  # thinking out loud takes minutes on a modest computer
        }
        try:
            async with httpx2.AsyncClient(timeout=PATIENCE, transport=self.transport) as web:
                answer = await web.post(f"{self.address}/chat/completions", json=body)
                answer.raise_for_status()
                return json.loads(answer.json()["choices"][0]["message"]["content"])
        except (httpx2.HTTPError, KeyError, IndexError, ValueError) as error:
            raise NoAnswer(str(error)) from error

    async def wake(self) -> None:
        """Bring it to memory ahead of time, while there is something else to do."""
        with suppress(NoAnswer):
            await self.fill("Answer in JSON.", "Say yes.", WAKING, longest=10)


WAKING = {"type": "object", "properties": {"yes": {"type": "boolean"}}, "required": ["yes"]}


async def find(
    address: str = ADDRESS, transport: httpx2.AsyncBaseTransport | None = None
) -> list[Model]:
    """The models this computer already has, best first."""
    try:
        async with httpx2.AsyncClient(timeout=PATIENCE, transport=transport) as web:
            answer = await web.get(f"{address}/models")
            answer.raise_for_status()
            here = {entry["id"] for entry in answer.json()["data"]}
    except (httpx2.HTTPError, KeyError, ValueError):
        return []
    return [Model(name, address, transport) for name in KNOWN if name in here]
