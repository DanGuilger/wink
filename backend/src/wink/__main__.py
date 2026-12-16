"""Opens Wink: starts the engine on this computer and shows it in a window."""

import argparse
import socket
import sys
import threading
import time
import webbrowser
from collections.abc import Generator, Sequence
from contextlib import contextmanager

import uvicorn

from wink import single, window
from wink.app import INTERFACE, create_app

HOST = "127.0.0.1"  # never reachable from another machine
DEFAULT_PORT = 4610
ANY_FREE_PORT = 0


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="wink", description="Open Wink.")
    parser.add_argument("--port", type=int, help="the window takes any free one by default")
    parser.add_argument("--no-window", action="store_true", help="only start the engine")
    args = parser.parse_args(arguments)
    if not INTERFACE.is_dir():
        sys.exit("The interface is not built yet. Run `pnpm build` first.")

    if args.no_window:
        with engine(args.port or DEFAULT_PORT) as address:
            print(f"Wink is awake at {address}. Press Ctrl+C to stop.")
            wait()
        return

    if not single.is_first(when_opened_again=window.bring_forward):
        return
    with engine(args.port or ANY_FREE_PORT) as address:
        if window.can_open():
            window.show(address)
        else:
            print(f"This system cannot show Wink's window, so it is in your browser: {address}")
            webbrowser.open(address)
            wait()


@contextmanager
def engine(port: int) -> Generator[str]:
    """Run the web application in the background and give its address."""
    listener = listen(port)
    # uvicorn's own log settings need a terminal, and Wink.exe has none.
    server = uvicorn.Server(uvicorn.Config(create_app(), log_level="warning", log_config=None))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    try:
        yield f"http://{HOST}:{listener.getsockname()[1]}"
    finally:
        server.should_exit = True
        thread.join(timeout=5)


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
