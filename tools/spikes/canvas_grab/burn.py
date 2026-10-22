"""CPU load for the diagnosis: one spinning process per core but one, for the given seconds."""
import multiprocessing
import sys
import time


def spin(seconds: float) -> None:
    end = time.time() + seconds
    x = 0
    while time.time() < end:
        x = (x * 1103515245 + 12345) % 2147483648


if __name__ == "__main__":
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 300
    procs = [multiprocessing.Process(target=spin, args=(seconds,)) for _ in range(max(1, multiprocessing.cpu_count() - 1))]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
