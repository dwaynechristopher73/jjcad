"""Run every case on every kernel, each in a fresh process, three times; compare with refs.json."""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from run import CASES

KERNELS = ["occt", "usdbrep", "smlibpy"]
REPEATS = 3
TIMEOUT = 180


def one(job):
    k, c, i = job
    try:
        p = subprocess.run([sys.executable, "run.py", k, c], capture_output=True, text=True, timeout=TIMEOUT)
        line = [l for l in p.stdout.splitlines() if l.startswith("JSON:")]
        if line:
            r = json.loads(line[-1][5:])
        else:
            r = {"kernel": k, "case": c, "status": "crashed", "error": f"exit {p.returncode}: {p.stderr.strip()[-300:]}"}
    except subprocess.TimeoutExpired:
        r = {"kernel": k, "case": c, "status": "timeout", "error": f"> {TIMEOUT} s"}
    r["run"] = i
    return r


if __name__ == "__main__":
    jobs = [(k, c, i) for c in CASES for k in KERNELS for i in range(REPEATS)]
    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(one, jobs))
    json.dump(results, open("results.json", "w"), indent=1)
    print("done", len(results))
