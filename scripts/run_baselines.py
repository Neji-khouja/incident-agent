"""Score the naive baselines on one split. Usage: python scripts/run_baselines.py dev"""
import json
import sys
from pathlib import Path

import pandas as pd


from incident_agent.baselines.naive import most_anomalous, random_ranking
from incident_agent.data.loader import load_case
from incident_agent.eval.metrics import ac_at_k, avg_at_k

split = sys.argv[1] if len(sys.argv) > 1 else "dev"
cases = json.loads(Path("configs/splits.json").read_text())[split]
methods = {"random": random_ranking, "most_anomalous": most_anomalous}

rows = []
for i, case_id in enumerate(cases, 1):
    inc = load_case(case_id)
    for name, method in methods.items():
        ranking = method(inc)
        truth = inc.root_cause_service
        rows.append(dict(case=case_id, suite=inc.suite, system=inc.system, fault=inc.fault, method=name,
                         rank=ranking.index(truth) + 1 if truth in ranking else None,
                         **{"AC@1": ac_at_k(ranking, truth, 1), "AC@3": ac_at_k(ranking, truth, 3),
                            "Avg@5": avg_at_k(ranking, truth)}))
    if i % 10 == 0:
        print(f"{i}/{len(cases)} cases done")

df = pd.DataFrame(rows)
out = Path(f"experiments/baselines_{split}.csv")
out.parent.mkdir(exist_ok=True)
df.to_csv(out, index=False)

scores = ["AC@1", "AC@3", "Avg@5"]
print("\nOverall\n", df.groupby("method")[scores].mean().round(2))
print("\nBy suite\n", df.groupby(["method", "suite"])[scores].mean().round(2))
print("\nBy fault (most_anomalous)\n",
      df[df.method == "most_anomalous"].groupby("fault")[scores].mean().round(2).sort_values("AC@1"))
print("\nRoot cause not found among services:", int(df["rank"].isna().sum()))
print("Saved ->", out)