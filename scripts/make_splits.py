"""Assign every RE2 + RE3 case to train / dev / test once. Run once, commit the output, never change it."""
import json
import random
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.incident_agent.data.loader import load_index

SEED = 42
DEV_SHARE = 0.2
OUT = Path("configs/splits.json")

idx = load_index()
idx = idx[idx["suite"].isin(["RE2", "RE3"])]
rng = random.Random(SEED)
splits = {"train": [], "dev": [], "test": []}

# Train Ticket = the system the agent never sees while being built
splits["test"] = sorted(idx[idx["system"] == "tt"].index)

# Online Boutique + Sock Shop: 20% dev inside each (suite, system, fault) group,
# so every fault type appears in dev
for _, group in idx[idx["system"] != "tt"].groupby(["suite", "system", "fault"]):
    cases = sorted(group.index)
    rng.shuffle(cases)
    n_dev = max(1, round(len(cases) * DEV_SHARE))
    splits["dev"] += cases[:n_dev]
    splits["train"] += cases[n_dev:]

splits = {k: sorted(v) for k, v in splits.items()}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps({"seed": SEED, **splits}, indent=2))
print({k: len(v) for k, v in splits.items()}, "->", OUT)