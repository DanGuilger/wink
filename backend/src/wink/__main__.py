"""Opens Wink: starts the engine on this computer and shows it in a window."""

import argparse
import os
import socket
import sys
import threading
import time
import webbrowser
from collections.abc import Generator, Sequence
from contextlib import contextmanager
from functools import partial
from pathlib import Path

import uvicorn

from wink import quiet, single, startup, window
from wink.app import INTERFACE, create_app
from wink.news.model import ADDRESS, find
from wink.news.model_setup import Setup
from wink.news.newsroom import Newsroom, sources_in
from wink.news.store import Store
from wink.news.story import Source

HOST = "127.0.0.1"  # never reachable from another machine
DEFAULT_PORT = 4610
ANY_FREE_PORT = 0


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="wink", description="Open Wink.")
    parser.add_argument("--port", type=int, help="the window takes any free one by default")
    parser.add_argument("--no-window", action="store_true", help="only start the engine")
    parser.add_argument("--forget", action="store_true", help="remember nothing after closing")
    parser.add_argument("--sites", type=Path, help="read the sites in this file instead")
    parser.add_argument("--model", default=ADDRESS, help="where the local model answers")
    parser.add_argument(
        startup.HIDDEN, dest="hidden", action="store_true", help="open without the window"
    )
    parser.add_argument("--leave", action="store_true", help="close the Wink that is open")
    args = parser.parse_args(arguments)
    if args.leave:
        sys.exit(0 if single.send_away() else 1)
    memory = ":memory:" if args.forget else home() / "wink.db"
    sites = sources_in(args.sites.read_text(encoding="utf-8")) if args.sites else None
    if not INTERFACE.is_dir():
        sys.exit("The interface is not built yet. Run `pnpm build` first.")

    if args.no_window:
        with engine(args.port or DEFAULT_PORT, Store(memory), sites, args.model) as address:
            print(f"Wink is awake at {address}. Press Ctrl+C to stop.")
            wait()
        return

    if not single.is_first(window.bring_forward, window.leave):
        return
    store = Store(memory)
    with engine(args.port or ANY_FREE_PORT, store, sites, args.model) as address:
        if window.can_open():
            window.show(address, args.hidden, partial(_first_time, store, "closed the window"))
        else:
            print(f"This system cannot show Wink's window, so it is in your browser: {address}")
            webbrowser.open(address)
            wait()


@contextmanager
def engine(
    port: int,
    store: Store,
    sites: list[Source] | None = None,
    model: str = ADDRESS,
) -> Generator[str]:
    """Run the web application in the background and give its address."""
    listener = listen(port)
    # uvicorn's own log settings need a terminal, and Wink.exe has none.
    newsroom = Newsroom(
        store,
        sites,
        find_models=partial(find, model),
        # Whoever is looking at Wink wants the news now.
        is_a_bad_moment=lambda: not window.is_open() and quiet.is_a_bad_moment(),
    )
    app = create_app(newsroom=newsroom, store=store, setup=Setup(newsroom.fly, model))
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning", log_config=None))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    try:
        yield f"http://{HOST}:{listener.getsockname()[1]}"
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        store.close()


def _first_time(store: Store, what: str) -> bool:
    """True only once for each thing, however many times Wink is opened."""
    if store.choice(what):
        return False
    store.choose(what, "yes")
    return True


def home() -> Path:
    """Where Wink keeps what it remembers, as each system expects."""
    if sys.platform == "win32":
        return Path(os.environ["LOCALAPPDATA"]) / "Wink"
    data = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(data) / "wink"


def listen(port: int) -> socket.socket:
    listener = socket.socket()
    if sys.platform != "win32":  # on Windows it would let two copies share the port
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        listener.bind((HOST, port))
    except OSError:
        listener.close()
        sys.exit(f"Another program is using port {port}.")
    listener.listen()  # a request that arrives early waits instead of failing
    return listener


def wait() -> None:
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
