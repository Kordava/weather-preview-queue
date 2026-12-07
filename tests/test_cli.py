"""Verify preview ordering, overload eviction, and shutdown completion."""

import asyncio
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipapp

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from preview_queue import PreviewQueue


class PreviewTest(unittest.IsolatedAsyncioTestCase):
    """Check queue behavior through an installed demo and a join boundary."""

    def test_installed_overload_demo(self):
        """Keep an active preview and return the newest waiting previews first."""
        with tempfile.TemporaryDirectory() as directory:
            app = Path(directory) / "preview"
            zipapp.create_archive(ROOT / "src", app, interpreter=sys.executable)
            output = subprocess.check_output([app, "demo"], cwd=directory, text=True, timeout=8)
        self.assertEqual(json.loads(output),
                         {"active": {"order": [1, 5, 4], "evicted": 2, "unfinished": 0,
                                     "in_flight_before_release": 1},
                          "burst": {"order": [5, 4, 3], "evicted": 2, "unfinished": 0}})

    async def test_join_waits_for_active_work(self):
        """Avoid announcing completion while an active preview remains after stop."""
        queue = PreviewQueue(1)
        queue.put("first")
        self.assertEqual(await queue.get(), "first")
        queue.put("old")
        queue.put("new")
        queue.stop()
        with self.assertRaises(RuntimeError):
            queue.put("late")
        joined = asyncio.create_task(queue.join())
        await asyncio.sleep(0)
        self.assertFalse(joined.done())
        self.assertEqual(await queue.get(), "new")
        queue.task_done()
        self.assertFalse(joined.done())
        queue.task_done()
        await asyncio.wait_for(joined, timeout=2)
        self.assertIsNone(await queue.get())
