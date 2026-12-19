"""PP77 (decision 635 (b)): every sketch command asked two far numbers at once, by the fuzz walk's own judge: which makers
give a design a number that is not finite, now that the split no longer raises on one. ``pairs.py <worker n of m> <n> <m> [most]``"""

import itertools
import json
import logging
import random
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, "C:/Users/dwayn/Documents/jjcad")
logging.disable(logging.CRITICAL)
from jjcad.core.plugins import PluginManager  # noqa: E402
from jjcad.core.registry import registry  # noqa: E402
from tests import hostile  # noqa: E402

n, m = int(sys.argv[1]), int(sys.argv[2])
most = int(sys.argv[3]) if len(sys.argv) > 3 else 400
PluginManager(registry).discover_builtin()
FAR = (1e308, -1e308, 1.5e154, 1e200, 1e100, 9.9e49, 1e-300)
specs = [s for s in registry.commands() if s.id.startswith("sketch.") and isinstance(s.example, dict)]
tmp = tempfile.mkdtemp(prefix="pp77pairs")
tally, faults = {}, []
for at, spec in enumerate(specs):
    if at % m != n:
        continue
    params = spec.example.get("params") or {}
    schema = spec.params if isinstance(spec.params, dict) else {}
    places = [
        w
        for w, v, c in hostile._places(params, schema)
        if (isinstance(v, (int, float)) and not isinstance(v, bool)) or (v is hostile.MISSING and isinstance(c, dict) and c.get("type") == "number")
    ]
    asks = [((a, b), (x, y)) for a, b in itertools.combinations(places, 2) for x in FAR for y in FAR]
    random.Random(spec.id).shuffle(asks)
    done = {"done": 0, "refused": 0, "fault": 0}
    t = time.time()
    for (a, b), (x, y) in asks[:most]:
        ask = hostile._put(hostile._put(params, a, x), b, y)
        answer = hostile.judge(registry, spec.id, ask, tmp)
        done[answer["verdict"]] = done.get(answer["verdict"], 0) + 1
        if hostile.a_fault(answer):
            faults.append({"command": spec.id, "places": [list(a), list(b)], "values": [x, y], "params": ask, **answer})
    if asks:
        tally[spec.id] = {"asked": min(len(asks), most), "of": len(asks), **done, "s": round(time.time() - t, 1)}
out = Path(".gate/pp77-spikes") / f"pairs-{n}.json"
out.write_text(json.dumps({"tally": tally, "faults": faults}, indent=1), encoding="utf-8")
print(n, "commands", len(tally), "faults", len(faults))
