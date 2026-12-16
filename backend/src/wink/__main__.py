"""Starts Wink on this computer and opens it in the browser."""

import argparse
import sys
import threading
import webbrowser

import uvicorn

from wink.app import INTERFACE, create_app

HOST = "127.0.0.1"  # never reachable from another machine


def main() -> None:
    parser = argparse.ArgumentParser(prog="wink", description="Open Wink on this computer.")
    parser.add_argument("--port", type=int, default=4610)
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = parser.parse_args()
    if not INTERFACE.is_dir():
        sys.exit("The interface is not built yet. Run `pnpm build` first.")

    if not args.no_browser:
        threading.Timer(1, webbrowser.open, [f"http://{HOST}:{args.port}"]).start()
    uvicorn.run(create_app(), host=HOST, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
