"""The web application: the API and the interface, served together."""

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, FastAPI, HTTPException
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

from wink import __version__
from wink.news.newsroom import Day, Newsroom
from wink.news.store import Store

PACKED = Path(__file__).with_name("interface")  # inside Wink.exe
BUILT = Path(__file__).resolve().parents[3] / "frontend" / "dist"  # in the repository
INTERFACE = PACKED if PACKED.is_dir() else BUILT
LOCAL_HOSTS = ["localhost", "127.0.0.1"]


class Status(BaseModel):
    version: str


class Interest(BaseModel):
    interested: bool | None


def create_app(interface: Path = INTERFACE, newsroom: Newsroom | None = None) -> FastAPI:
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
    app.include_router(_api(newsroom or Newsroom(Store(":memory:"))))
    if interface.is_dir():
        app.mount("/", StaticFiles(directory=interface, html=True))
    return app


def _api(newsroom: Newsroom) -> APIRouter:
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

    return api
