"""Queue waiting weather previews in freshness order with completion accounting."""

import asyncio
from collections import deque


class PreviewQueue:
    """Retain the newest waiting previews while tracking active work separately."""

    def __init__(self, capacity):
        """Set a positive waiting capacity and initialize queue events."""
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.waiting = deque()
        self.evicted = 0
        self.unfinished = 0
        self.closed = False
        self.available = asyncio.Event()
        self.drained = asyncio.Event()
        self.drained.set()

    def put(self, preview):
        """Admit a preview and evict the oldest waiting one at capacity."""
        if self.closed:
            raise RuntimeError("preview queue is closed")
        if preview is None:
            raise ValueError("a preview must not be None")
        if len(self.waiting) == self.capacity:
            self.waiting.popleft()
            self.evicted += 1
        else:
            self.unfinished += 1
        self.waiting.append(preview)
        self.drained.clear()
        self.available.set()

    async def get(self):
        """Return the newest waiting preview or None after the closed queue drains."""
        while not self.waiting:
            if self.closed:
                return None
            self.available.clear()
            await self.available.wait()
        return self.waiting.pop()

    def task_done(self):
        """Account for completing one preview that has already been taken."""
        if self.unfinished <= len(self.waiting):
            raise ValueError("no active preview to complete")
        self.unfinished -= 1
        if not self.unfinished:
            self.drained.set()

    def stop(self):
        """Stop admission and wake consumers to finish the retained work."""
        self.closed = True
        self.available.set()

    async def join(self):
        """Wait for all retained and active previews to finish."""
        await self.drained.wait()
