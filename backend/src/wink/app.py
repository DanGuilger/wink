"""The web application: the API and the interface, served together."""

from pathlib import Path

from fastapi import APIRouter, FastAPI
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

from wink import __version__

PACKED = Path(__file__).with_name("interface")  # inside Wink.exe
BUILT = Path(__file__).resolve().parents[3] / "frontend" / "dist"  # in the repository
INTERFACE = PACKED if PACKED.is_dir() else BUILT
LOCAL_HOSTS = ["localhost", "127.0.0.1"]

api = APIRouter(prefix="/api")


class Status(BaseModel):
    version: str


@api.get("/status", operation_id="getStatus")
def status() -> Status:
    """Tells the interface that Wink is awake, and which version it is."""
    return Status(version=__version__)


def create_app(interface: Path = INTERFACE) -> FastAPI:
    # The built-in docs pages load scripts from a CDN, and nothing in Wink goes online.
    app = FastAPI(title="Wink", version=__version__, docs_url=None, redoc_url=None)
    # A website cannot reach Wink by pointing its own domain at this machine.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)
    app.include_router(api)
    if interface.is_dir():
        app.mount("/", StaticFiles(directory=interface, html=True))
    return app
