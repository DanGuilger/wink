"""The web application: the API and the interface, served together."""

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, FastAPI, HTTPException
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

from wink import __version__, startup
from wink.news.kinds import SUBJECTS
from wink.news.model_setup import ModelSetup, Setup
from wink.news.newsroom import Day, Newsroom
from wink.news.store import Store
from wink.news.taste import CLEAR, Taste

PACKED = Path(__file__).with_name("interface")  # inside Wink.exe
BUILT = Path(__file__).resolve().parents[3] / "frontend" / "dist"  # in the repository
INTERFACE = PACKED if PACKED.is_dir() else BUILT
STARTS = "starts with the computer"
LOCAL_HOSTS = ["localhost", "127.0.0.1"]


class Status(BaseModel):
    version: str


class Interest(BaseModel):
    interested: bool | None


class Start(BaseModel):
    """Whether Wink opens with the computer."""

    possible: bool
    on: bool
    asked: bool  # whether the reader already answered


class Trait(BaseModel):
    """Something about the news the reader likes or not, like a subject or a company."""

    id: str  # what sort of trait it is and which one, as in subject:ai
    level: Literal[-1, 0, 1]  # less of it, as usual, or more
    yes: int  # answers that taught it
    no: int
    corrected: bool  # whether the reader set it


class Learned(BaseModel):
    """What Wink learned, and every subject the reader can set."""

    traits: list[Trait]
    answers: int


class Correction(BaseModel):
    level: Literal[-1, 0, 1] | None  # None goes back to what was learned


class StartChoice(BaseModel):
    on: bool


def create_app(
    interface: Path = INTERFACE,
    newsroom: Newsroom | None = None,
    store: Store | None = None,
    setup: Setup | None = None,
) -> FastAPI:
    store = store or Store(":memory:")
    newsroom_ = newsroom or Newsroom(store)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        work = asyncio.create_task(newsroom.work()) if newsroom else None
        yield
        if work:
            work.cancel()

    # The built-in docs pages load scripts from a CDN, and the window only reaches Wink.
    app = FastAPI(
        title="Wink", version=__version__, docs_url=None, redoc_url=None, lifespan=lifespan
    )
    # A website cannot reach Wink by pointing its own domain at this machine.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)
    app.include_router(_api(newsroom_, store, setup or Setup(newsroom_.fly)))
    if interface.is_dir():
        app.mount("/", StaticFiles(directory=interface, html=True))
    return app


def _learned(taste: Taste, answers: int) -> Learned:
    known = taste.learned()
    others = [trait for trait in map("subject:{}".format, SUBJECTS) if trait not in known]
    return Learned(
        answers=answers,
        traits=[
            Trait(
                id=trait,
                level=0 if abs(taste.of(trait)) < CLEAR else 1 if taste.of(trait) > 0 else -1,
                yes=taste.answers[trait][True],
                no=taste.answers[trait][False],
                corrected=trait in taste.corrections,
            )
            for trait in [*known, *others]
        ],
    )


def _api(newsroom: Newsroom, store: Store, setup: Setup) -> APIRouter:
    api = APIRouter(prefix="/api")

    @api.get("/status", operation_id="getStatus")
    def status() -> Status:  # pyright: ignore[reportUnusedFunction]
        """Tells the interface that Wink is awake, and which version it is."""
        return Status(version=__version__)

    @api.get("/day", operation_id="getDay")
    def today() -> Day:  # pyright: ignore[reportUnusedFunction]
        """The topics of the day, and whether Wink is out looking for more."""
        return newsroom.today()

    @api.post("/flights", operation_id="sendOut", status_code=202)
    def send_out(after: BackgroundTasks) -> None:  # pyright: ignore[reportUnusedFunction]
        """Sends Wink out for news now, instead of waiting for the next trip."""
        after.add_task(newsroom.fly)

    @api.put("/topics/{topic}/interest", operation_id="sayInterest", status_code=204)
    def say(topic: str, interest: Interest) -> None:  # pyright: ignore[reportUnusedFunction]
        """Remembers whether a topic interests the reader."""
        if not newsroom.say(topic, interest.interested):
            raise HTTPException(404, "There is no such topic today")

    @api.get("/taste", operation_id="getTaste")
    def taste() -> Learned:  # pyright: ignore[reportUnusedFunction]
        """What Wink learned from the answers of the reader."""
        return _learned(newsroom.taste(), len(store.lessons()))

    @api.put("/taste/{trait}", operation_id="correctTaste")
    def correct(trait: str, correction: Correction) -> Learned:  # pyright: ignore[reportUnusedFunction]
        """What the reader says about their own taste wins over what was learned."""
        if trait not in {one.id for one in taste().traits}:
            raise HTTPException(404, "There is no such trait")
        store.correct(trait, correction.level)
        return taste()

    @api.delete("/taste", operation_id="forgetTaste")
    def forget() -> Learned:  # pyright: ignore[reportUnusedFunction]
        """Starts again, as if nothing had ever been answered."""
        store.forget_taste()
        return taste()

    @api.get("/model", operation_id="getModel")
    async def model() -> ModelSetup:  # pyright: ignore[reportUnusedFunction]
        """What is missing for Wink to write in its own words."""
        return await setup.look()

    @api.post("/model", operation_id="bringModel", status_code=202)
    async def bring() -> None:  # pyright: ignore[reportUnusedFunction]
        """Gets what is missing. Only when the reader asks."""
        setup.start()

    @api.delete("/model", operation_id="stopModel", status_code=204)
    async def stop() -> None:  # pyright: ignore[reportUnusedFunction]
        """Gives up getting it. What already came is used next time."""
        setup.stop()

    @api.get("/start", operation_id="getStart")
    def start() -> Start:  # pyright: ignore[reportUnusedFunction]
        """Whether Wink opens with the computer, and whether it may offer to."""
        asked = startup.is_on() or store.choice(STARTS) is not None
        return Start(possible=startup.is_possible(), on=startup.is_on(), asked=asked)

    @api.put("/start", operation_id="chooseStart")
    def choose(choice: StartChoice) -> Start:  # pyright: ignore[reportUnusedFunction]
        """The reader's answer. Wink never turns this on by itself."""
        if startup.is_possible():
            startup.turn(choice.on)
        store.choose(STARTS, "yes" if choice.on else "no")
        return start()

    return api
