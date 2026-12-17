"""Does for real what the "Get it" button does, and tells each step. Used by CI."""

import asyncio
import sys
import time

from wink.news import model
from wink.news.model_setup import ModelSetup, Setup

SAY_EVERY = 15  # seconds


async def get() -> ModelSetup:
    async def nothing_else() -> None:
        """The day would be told here."""

    setup = Setup(nothing_else)
    print("Missing:", (await setup.look()).missing, flush=True)
    setup.start()
    said = 0.0
    while True:
        now = await setup.look()
        if now.step == "done" or now.problem:
            return now
        if time.monotonic() - said > SAY_EVERY:
            said = time.monotonic()
            print(f"{now.step}: {now.got} of {now.of} GB", flush=True)
        await asyncio.sleep(1)


async def main() -> None:
    result = await get()
    if result.problem:
        sys.exit(f"It stopped: {result.problem}")
    (writer, *_) = await model.find()
    started = time.monotonic()
    await writer.wake()
    print(f"{writer.name} is here, and woke up in {time.monotonic() - started:.0f} s")


if __name__ == "__main__":
    asyncio.run(main())
