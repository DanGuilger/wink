"""The local model, through the interface every local runtime speaks (decision 0002)."""

import json
import time
from dataclasses import dataclass
from typing import Any

import httpx2

ADDRESS = "http://127.0.0.1:11434/v1"  # Ollama
# The ones tried in docs/experiments/2026-12-small-models.md, best first. The large one
# is used only by whoever already has it, on a computer where it is quick.
LARGE = ("gemma4:12b",)
SMALL = ("gemma4:e2b", "qwen3.5:4b", "qwen3.5:2b")
QUICK = 20.0  # tokens per second
PATIENCE = httpx2.Timeout(300, connect=3)


class NoAnswer(Exception):
    """The model is not there, or said something that cannot be used."""


@dataclass(frozen=True)
class Model:
    name: str
    address: str = ADDRESS
    transport: httpx2.AsyncBaseTransport | None = None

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

    async def pace(self) -> float:
        """How many tokens it writes per second here, once it is in memory."""
        body = {
            "model": self.name,
            "messages": [{"role": "user", "content": "Count from 1 to 40, in digits."}],
            "max_tokens": 60,
            "reasoning_effort": "none",
        }
        try:
            async with httpx2.AsyncClient(timeout=PATIENCE, transport=self.transport) as web:
                where = f"{self.address}/chat/completions"
                (await web.post(where, json=body)).raise_for_status()  # loads the model
                started = time.monotonic()
                answer = await web.post(where, json=body)
                spent = time.monotonic() - started
            return answer.json()["usage"]["completion_tokens"] / max(spent, 1e-3)
        except (httpx2.HTTPError, KeyError, ValueError):
            return 0.0


async def find(
    address: str = ADDRESS, transport: httpx2.AsyncBaseTransport | None = None
) -> list[Model]:
    """The models this computer already has and runs well, best first."""
    try:
        async with httpx2.AsyncClient(timeout=PATIENCE, transport=transport) as web:
            answer = await web.get(f"{address}/models")
            answer.raise_for_status()
            here = {entry["id"] for entry in answer.json()["data"]}
    except (httpx2.HTTPError, KeyError, ValueError):
        return []
    large = [Model(name, address, transport) for name in LARGE if name in here]
    small = [Model(name, address, transport) for name in SMALL if name in here]
    # The small ones are the last resort, so nobody needs to ask how quick they are.
    return [found for found in large if await found.pace() >= QUICK] + small[:1]
