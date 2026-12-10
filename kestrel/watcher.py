"""Pick up article edits. A background thread checks file modification times and
rebuilds the index when anything is added, changed or deleted.

Polling every 30 seconds keeps us far inside the 15-minute target with no extra
dependency. In production the same `refresh()` call would be triggered by a
webhook from the help-centre CMS instead.
"""
import os
import threading
import time

from .articles import load_dir
from .retrieval import BM25Index


class ArticleWatcher:
    def __init__(self, directory: str, index: BM25Index, interval_s: float = 30):
        self.directory, self.index, self.interval_s = directory, index, interval_s
        self._snapshot: dict[str, float] = {}
        self._stop = threading.Event()
        self.last_reload: float | None = None

    def _scan(self) -> dict[str, float]:
        return {n: os.path.getmtime(os.path.join(self.directory, n))
                for n in os.listdir(self.directory) if n.endswith(".md")}

    def refresh(self, force: bool = False) -> bool:
        snap = self._scan()
        if force or snap != self._snapshot:
            self.index.build(load_dir(self.directory))
            self._snapshot = snap
            self.last_reload = time.time()
            return True
        return False

    def start(self) -> None:
        self.refresh(force=True)
        t = threading.Thread(target=self._loop, daemon=True)
        t.start()

    def _loop(self) -> None:
        while not self._stop.wait(self.interval_s):
            try:
                self.refresh()
            except Exception as e:  # keep serving the last good index
                print(f"[watcher] reindex failed, keeping old index: {e}")

    def stop(self) -> None:
        self._stop.set()
