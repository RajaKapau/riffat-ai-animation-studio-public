"""Offline unit pulse through the unmodified R5.3 spring. No scene access."""
import json
from pathlib import Path
import sys
import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "r53"))
from physics import spring, delay


def probe():
    cfg = json.loads((here.parent / "r53/profiles/bentham.json").read_text())
    load = np.zeros((91, 3))
    load[10, 0] = 1.
    results = {}
    for key, steps in (("hair", 2), ("ribbon", 6), ("tab", 2), ("pleat", 3)):
        params = cfg["families"][key]
        x = spring(load, params, 30)
        assert np.isfinite(x).all() and np.array_equal(x, spring(load, params, 30))
        rows = []
        for k in (1, steps):
            y = delay(x, params["lag"] * (k-1))[:, 0]
            m = np.abs(y)
            above = np.flatnonzero(m > m.max()*.05)
            assert above[-1] < len(y)-1 and m.max() > 0
            rows.append(dict(order=k, peak_after_frames=int(m.argmax()-10),
                             stable_to_5pct_after_frames=int(above[-1]+1-10)))
        results[key] = rows
    return results


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
