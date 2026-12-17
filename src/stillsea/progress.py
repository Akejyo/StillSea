import msvcrt
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path


@contextmanager
def exclusive(paths, output=None):
    locks = [paths.root / ".writer.lock"]
    if output:
        target = Path(output).resolve()
        target.parent.mkdir(exist_ok=True, parents=True)
        locks.append(target.with_name("." + target.name + ".writer.lock"))
    with ExitStack() as stack:
        for name in locks:
            handle = stack.enter_context(name.open("a+b"))
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as e:
                raise RuntimeError(f"Active writer: {name}") from e
        yield


class Progress:
    def __init__(self, total, step, dest):
        self.start = time.monotonic()
        self.total = total
        self.parts = (total + step - 1) // step
        self.done = 0
        self.reused = 0
        self.index = 0
        self.dest = dest

    def show(self, n):
        sec = max(0.0001, time.monotonic() - self.start)
        current = self.done + n
        fps = (current - self.reused) / sec
        eta = f"{(self.total - current) / fps:.0f}s" if fps else "..."
        print(
            f"Encoding {self.index + 1}/{self.parts} | {current}/{self.total} frames | {100 * current / self.total:.2f}% | {fps:.2f} fps | elapsed {sec:.1f}s | ETA {eta} | completed {self.index}/{self.parts} | {self.dest}",
            flush=True,
        )

    def finish(self, n, reused):
        if reused:
            self.reused += n
        self.show(n)
        self.done += n
        self.index += 1
        print(f"Committed {self.index}/{self.parts}", flush=True)
