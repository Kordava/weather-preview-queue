# Weather Preview Queue

A forecast operator gets the freshest available previews during a synthetic burst. With capacity three and five submissions, the processor reads previews 5, 4, and 3, and two waiting previews are evicted.

[Run and verify the demo](#run-and-verify-the-demo).

## Run and verify the demo

Use CPython 3.12.x and a POSIX shell with `mktemp` and `diff`. Verified on Linux with CPython 3.12.3. In a Bash shell, start in the repository root.
The zipapp is installed as an executable in a temporary directory, and the
demo calls it from that directory.

```bash
set -euo pipefail
project=$(pwd)
demo_dir=$(mktemp -d)
trap 'rm -rf -- "$demo_dir"' EXIT
tool="$demo_dir/weather-preview-queue"
python3.12 -B -m zipapp src -p '/usr/bin/env python3.12' -o "$tool"
cd "$demo_dir"
"$tool" demo | diff -u "$project/examples/expected.json" -
cd "$project"
python3.12 -B -m unittest discover -s tests -v
```

The comparison prints nothing. The overload case returns previews 5, 4, and 3. The active-frame case completes preview 1 before processing the newer retained previews, and shutdown leaves zero unfinished work.

## Why in-flight frames sit outside the queue

A waiting frame can be evicted to shorten the backlog. A running frame already belongs to the processor. The [queue](src/preview_queue.py) tracks both groups for completion, and replaces the oldest waiting frame at capacity without increasing unfinished work. The [tests](tests/test_cli.py) exercise the overload and controlled slow-worker scenarios.
