"""Gets a model for whoever has none: Ollama, which runs it, and the model itself.

It only happens when the reader asks for it, and it is the only time Wink brings a program
to the computer. So the file has to be signed by who makes it, or it is thrown away.
"""

import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import suppress
from pathlib import Path
from typing import Literal

import httpx2
from pydantic import BaseModel

from wink.news.model import ADDRESS, KNOWN

RUNTIME = "https://ollama.com/download/OllamaSetup.exe"
RUNTIME_BYTES = 2.2e9  # about, until the server says
SIGNED_BY = "O=Ollama Inc."
QUIETLY = ("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART")
# What each model weighs, in bytes, and the graphics memory the larger one asks for.
BYTES = {"gemma4:e4b": 6.6e9, "gemma4:e2b": 4.6e9}
LARGE_NEEDS = 8_000  # MB
ROOM = 1.5  # times the download: the installer unpacks before it cleans up
SLOW_WEB = httpx2.Timeout(60, connect=10)
WAKES_IN = 120  # seconds for Ollama to answer after it is installed
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

Step = Literal["idle", "runtime", "installing", "model", "done"]
Problem = Literal["", "room", "connection", "signature", "runtime"]


class ModelSetup(BaseModel):
    """What is missing to write, and how far Wink is in getting it."""

    missing: Literal["nothing", "model", "everything"]
    possible: bool  # whether Wink can get it by itself on this system
    gigabytes: float  # to get in all
    step: Step
    got: float  # gigabytes of this step
    of: float
    problem: Problem


class Trouble(Exception):
    def __init__(self, problem: Problem) -> None:
        super().__init__(problem)
        self.problem: Problem = problem


class Setup:
    def __init__(
        self,
        when_done: Callable[[], Awaitable[None]],
        address: str = ADDRESS,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self._when_done = when_done
        self._ollama = address.removesuffix("/v1")
        self._transport = transport
        self._work: asyncio.Task[None] | None = None
        self._step: Step = "idle"
        self._got = self._of = 0.0
        self._problem: Problem = ""

    async def look(self) -> ModelSetup:
        here = await self._models()
        ready = here is not None and any(name in here for name in KNOWN)
        size = 0.0 if ready else BYTES[await asyncio.to_thread(best_model)]
        if here is None and not installed():
            size += RUNTIME_BYTES
        return ModelSetup(
            missing="nothing" if ready else "everything" if here is None else "model",
            possible=here is not None or sys.platform == "win32",
            gigabytes=round(size / 1e9, 1),
            step=self._step,
            got=round(self._got / 1e9, 2),
            of=round(self._of / 1e9, 2),
            problem=self._problem,
        )

    def start(self) -> None:
        """Get what is missing. A second call while at it does nothing."""
        if self._work and not self._work.done():
            return
        self._problem = ""
        self._begin("installing", 0)  # so whoever asks right now sees that it began
        self._work = asyncio.create_task(self._get())

    def stop(self) -> None:
        if self._work:
            self._work.cancel()
        self._step, self._problem = "idle", ""

    async def _get(self) -> None:
        try:
            if await self._models() is None:
                await self._get_runtime()
            name = await asyncio.to_thread(best_model)
            self._begin("model", BYTES[name])
            _need_room_for(BYTES[name])
            async for got, of in self._pull(name):
                self._got, self._of = got, of
        except Trouble as trouble:
            self._step, self._problem = "idle", trouble.problem
            return
        self._step = "done"
        await self._when_done()

    def _begin(self, step: Step, size: float) -> None:
        self._step, self._got, self._of = step, 0.0, size

    async def _get_runtime(self) -> None:
        program = installed()
        if program:  # it is there, and only asleep
            self._begin("installing", 0)
            await asyncio.to_thread(_open, program)
        else:
            self._begin("runtime", RUNTIME_BYTES)
            _need_room_for(RUNTIME_BYTES * ROOM)
            with tempfile.TemporaryDirectory(prefix="wink-") as folder:
                file = Path(folder) / "OllamaSetup.exe"
                await self._download(file)
                self._begin("installing", 0)
                if not await asyncio.to_thread(is_signed, file):
                    raise Trouble("signature")
                await asyncio.to_thread(_run, file)
        for _ in range(WAKES_IN):
            if await self._models() is not None:
                return
            await asyncio.sleep(1)
        raise Trouble("runtime")

    async def _download(self, file: Path) -> None:
        try:
            async with (
                httpx2.AsyncClient(
                    timeout=SLOW_WEB, follow_redirects=True, transport=self._transport
                ) as web,
                web.stream("GET", RUNTIME) as answer,
            ):
                answer.raise_for_status()
                self._of = float(answer.headers.get("Content-Length", self._of))
                with file.open("wb") as out:
                    async for part in answer.aiter_bytes(1 << 20):
                        await asyncio.to_thread(out.write, part)
                        self._got += len(part)
        except httpx2.HTTPError as error:
            raise Trouble("connection") from error

    async def _pull(self, name: str) -> AsyncGenerator[tuple[float, float]]:
        """Ollama gets the model, and tells how far it is in each of its files."""
        files: dict[str, tuple[float, float]] = {}
        try:
            async with (
                httpx2.AsyncClient(timeout=SLOW_WEB, transport=self._transport) as web,
                web.stream("POST", f"{self._ollama}/api/pull", json={"model": name}) as answer,
            ):
                answer.raise_for_status()
                async for line in answer.aiter_lines():
                    said = json.loads(line or "{}")
                    if said.get("error"):
                        raise Trouble("connection")
                    if said.get("total"):
                        files[said["digest"]] = (said.get("completed", 0), said["total"])
                        whole = max(BYTES[name], sum(of for _, of in files.values()))
                        yield sum(got for got, _ in files.values()), whole
        except (httpx2.HTTPError, ValueError) as error:
            raise Trouble("connection") from error

    async def _models(self) -> set[str] | None:
        """The ones Ollama has, or None when it does not answer."""
        try:
            async with httpx2.AsyncClient(
                timeout=httpx2.Timeout(10, connect=3), transport=self._transport
            ) as web:
                answer = await web.get(f"{self._ollama}/api/tags")
                answer.raise_for_status()
                return {entry["name"] for entry in answer.json()["models"]}
        except (httpx2.HTTPError, KeyError, ValueError):
            return None


def best_model() -> str:
    """The larger one only where a graphics card can hold it."""
    card = shutil.which("nvidia-smi")
    if not card:
        return KNOWN[-1]
    with suppress(OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        question = [card, "--query-gpu=memory.total", "--format=csv,noheader,nounits"]
        said = subprocess.run(
            question, capture_output=True, text=True, timeout=10, creationflags=NO_WINDOW
        )
        if float(said.stdout.split()[0]) >= LARGE_NEEDS:
            return KNOWN[0]
    return KNOWN[-1]


def installed() -> Path | None:
    if sys.platform != "win32":
        return None
    program = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Ollama" / "ollama.exe"
    return program if program.is_file() else None


def is_signed(file: Path) -> bool:
    """Whether Windows trusts the signature and it belongs to who makes Ollama."""
    ask = (
        "$s = Get-AuthenticodeSignature -LiteralPath $env:WINK_FILE;"
        " if ($s.Status -eq 'Valid') { $s.SignerCertificate.Subject }"
    )
    # The one that comes with Windows. Modules of a newer PowerShell, which may have opened
    # Wink, would keep it from checking anything.
    program = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    around = {name: value for name, value in os.environ.items() if name != "PSMODULEPATH"}
    said = subprocess.run(
        [program, "-NoProfile", "-NonInteractive", "-Command", ask],
        capture_output=True,
        text=True,
        env=around | {"WINK_FILE": str(file)},
        creationflags=NO_WINDOW,
    )
    return SIGNED_BY in said.stdout


def _run(installer: Path) -> None:
    if subprocess.run([installer, *QUIETLY], creationflags=NO_WINDOW).returncode:
        raise Trouble("runtime")


def _open(program: Path) -> None:
    subprocess.Popen([program, "serve"], creationflags=NO_WINDOW)


def _need_room_for(size: float) -> None:
    if shutil.disk_usage(Path.home()).free < size + 1e9:
        raise Trouble("room")
