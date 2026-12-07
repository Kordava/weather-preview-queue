"""Demonstrate freshness and completion in a bounded preview queue."""

import argparse
import asyncio
import json

from preview_queue import PreviewQueue


async def consume(queue, rendered, started=None, release=None):
    """Render previews and optionally hold the first preview in flight."""
    while (preview := await queue.get()) is not None:
        try:
            if started is not None and not started.is_set():
                started.set()
                await release.wait()
            rendered.append(preview)
        finally:
            queue.task_done()


async def demo():
    """Collect both a preloaded burst and a burst against a running worker."""
    burst = PreviewQueue(3)
    for preview in range(1, 6):
        burst.put(preview)
    burst.stop()
    first = []
    await consume(burst, first)
    await burst.join()

    active = PreviewQueue(2)
    active.put(1)
    second = []
    started, release = asyncio.Event(), asyncio.Event()
    task = asyncio.create_task(consume(active, second, started, release))
    await started.wait()
    for preview in range(2, 6):
        active.put(preview)
    active.stop()
    in_flight = active.unfinished - len(active.waiting)
    release.set()
    await active.join()
    await task
    return {"burst": {"order": first, "evicted": burst.evicted, "unfinished": burst.unfinished},
            "active": {"order": second, "evicted": active.evicted, "unfinished": active.unfinished,
                       "in_flight_before_release": in_flight}}


def main():
    """Run the deterministic overload demo and print queue outcomes."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["demo"])
    parser.parse_args()
    print(json.dumps(asyncio.run(asyncio.wait_for(demo(), timeout=6)), sort_keys=True))


if __name__ == "__main__":
    main()
