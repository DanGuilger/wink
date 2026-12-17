import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

import httpx2
import pytest

from wink.news import model_setup
from wink.news.model_setup import ModelSetup, Setup

MODEL = "gemma4:e2b"


class Computer:
    """Ollama as these tests know it, and the site it comes from."""

    def __init__(self) -> None:
        self.awake = False
        self.models: list[str] = []
        self.pulls: list[dict[str, Any]] = [
            {"status": "pulling", "digest": "a", "total": 3e9, "completed": 1e9},
            {"status": "pulling", "digest": "a", "total": 3e9, "completed": 3e9},
            {"status": "success"},
        ]
        self.site = httpx2.Response(200, content=b"program")
        self.ran: list[bytes] = []

    def answer(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "ollama.com":
            return self.site
        if not self.awake:
            raise httpx2.ConnectError("asleep")
        if request.url.path == "/api/tags":
            return httpx2.Response(200, json={"models": [{"name": m} for m in self.models]})
        assert json.loads(request.content) == {"model": MODEL}
        self.models.append(MODEL)
        return httpx2.Response(200, text="\n".join(json.dumps(line) for line in self.pulls))

    def run(self, file: Path) -> None:
        self.ran.append(file.read_bytes())
        self.awake = True


@pytest.fixture
def computer(monkeypatch: pytest.MonkeyPatch) -> Computer:
    here = Computer()
    monkeypatch.setattr(model_setup, "_run", here.run)
    monkeypatch.setattr(model_setup, "is_signed", lambda _: True)  # pyright: ignore
    monkeypatch.setattr(model_setup, "installed", lambda: None)
    monkeypatch.setattr(model_setup, "best_model", lambda: MODEL)
    monkeypatch.setattr(model_setup, "WAKES_IN", 1)
    monkeypatch.setattr(model_setup, "_need_room_for", lambda _: None)  # pyright: ignore
    return here


def get(computer: Computer) -> tuple[ModelSetup, ModelSetup, int]:
    """What is missing before and after, and how many times the day was told again."""
    told = 0

    async def tell() -> None:
        nonlocal told
        told += 1

    async def both() -> tuple[ModelSetup, ModelSetup]:
        setup = Setup(tell, transport=httpx2.MockTransport(computer.answer))
        before = await setup.look()
        setup.start()
        setup.start()  # an impatient second click
        while (await setup.look()).step not in ("idle", "done"):
            await asyncio.sleep(0.01)
        return before, await setup.look()

    before, after = asyncio.run(both())
    return before, after, told


def test_gets_everything_and_tells_the_day_again(computer: Computer):
    before, after, told = get(computer)

    assert (before.missing, before.gigabytes) == ("everything", 6.8)
    assert computer.ran == [b"program"]
    assert (after.missing, after.step, told) == ("nothing", "done", 1)


def test_gets_only_the_model_when_ollama_is_there(computer: Computer):
    computer.awake = True

    before, after, told = get(computer)

    assert (before.missing, before.gigabytes) == ("model", 4.6)
    assert computer.ran == []
    assert (after.step, told) == ("done", 1)


def test_wakes_an_ollama_that_is_only_asleep(
    computer: Computer, monkeypatch: pytest.MonkeyPatch
):
    def wake(_: Path) -> None:
        computer.awake = True

    monkeypatch.setattr(model_setup, "installed", lambda: Path("ollama.exe"))
    monkeypatch.setattr(model_setup, "_open", wake)

    before, after, _ = get(computer)

    assert before.gigabytes == 4.6
    assert computer.ran == []
    assert after.step == "done"


def test_never_runs_a_program_without_the_right_signature(
    computer: Computer, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(model_setup, "is_signed", lambda _: False)  # pyright: ignore

    _, after, told = get(computer)

    assert computer.ran == []
    assert (after.step, after.problem, told) == ("idle", "signature", 0)


def test_says_when_the_connection_fails(computer: Computer):
    computer.site = httpx2.Response(503)
    _, after, _ = get(computer)
    assert after.problem == "connection"

    computer.awake = True
    computer.pulls = [{"error": "no route to host"}]
    _, after, _ = get(computer)
    assert after.problem == "connection"


def test_says_when_there_is_no_room(computer: Computer, monkeypatch: pytest.MonkeyPatch):
    def full(_: float) -> None:
        raise model_setup.Trouble("room")

    monkeypatch.setattr(model_setup, "_need_room_for", full)

    _, after, _ = get(computer)

    assert (after.problem, computer.ran) == ("room", [])


@pytest.mark.skipif(sys.platform != "win32", reason="Windows checks the signature")
def test_the_signature_is_checked_wherever_wink_was_opened_from(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Windows signs its own programs, and nobody signed the other one."""
    # What a newer PowerShell leaves behind: the same module, which the old one cannot load.
    newer = tmp_path / "Microsoft.PowerShell.Security"
    newer.mkdir()
    (newer / "Microsoft.PowerShell.Security.psd1").write_text(
        "@{ ModuleVersion = '7.0'; PowerShellVersion = '7.0';"
        " CmdletsToExport = 'Get-AuthenticodeSignature' }"
    )
    monkeypatch.setenv("PSModulePath", str(tmp_path))
    monkeypatch.setattr(model_setup, "SIGNED_BY", "O=Microsoft Corporation")
    signed = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    unsigned = tmp_path / "unsigned.exe"
    unsigned.write_bytes(b"MZ")

    assert model_setup.is_signed(signed)
    assert not model_setup.is_signed(unsigned)
