"""A sampling profile: the main thread's stack read every few milliseconds from another thread (cProfile on 3.12 loses the
kernel's calls, so its totals were half the wall time)."""

from __future__ import annotations

import sys
import threading
import time
from collections import Counter


class Sampled:
    def __init__(self, name: str, rows: int = 25, every: float = 0.002, thread: int | None = None) -> None:
        self.name, self.rows, self.every, self.thread = name, rows, every, thread or threading.get_ident()
        self.own, self.under, self.n = Counter(), Counter(), 0
        self.stop = threading.Event()

    def _run(self) -> None:
        while not self.stop.is_set():
            frame = sys._current_frames().get(self.thread)
            seen = set()
            first = True
            while frame is not None:
                code = frame.f_code
                where = f"{code.co_filename.replace(chr(92), '/').split('jjcad/', 1)[-1][-48:]}:{code.co_name}"
                if first:
                    self.own[f"{where}:{frame.f_lineno}"] += 1
                    first = False
                seen.add(where)
                frame = frame.f_back
            for where in seen:
                self.under[where] += 1
            self.n += 1
            time.sleep(self.every)

    def __enter__(self):
        self.t = time.perf_counter()
        self.sampler = threading.Thread(target=self._run, daemon=True)
        self.sampler.start()
        return self

    def __exit__(self, *_exc) -> None:
        seconds = time.perf_counter() - self.t
        self.stop.set()
        self.sampler.join()
        each = seconds / max(1, self.n)
        print(f"===== {self.name}: {seconds:.3f} s, {self.n} samples")
        print("  -- under")
        for where, n in self.under.most_common(self.rows):
            print(f"  {n * each:8.3f}  {where}")
        print("  -- own lines")
        for where, n in self.own.most_common(self.rows):
            print(f"  {n * each:8.3f}  {where}")
