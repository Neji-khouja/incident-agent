"""Run the published BARO method on one split. Use the separate RCAEval environment.
Usage: python scripts/run_baro.py dev"""
import json
import sys
from pathlib import Path

import pandas as pd
from RCAEval.e2e import baro

from incident_agent.baselines.naive import service_of_columns
from incident_agent.data.loader import load_case, load_metrics
from incident_agent.eval.metrics import ac_at_k, avg_at_k

split = sys.argv[1] if len(sys.argv) > 1 else "dev"
cases = json.loads(Path("configs/splits.json").read_text())[split]

rows = []
for i, case_id in enumerate(cases, 1):
    inc = load_case(case_id)
    data = load_metrics(inc).reset_index()                 # BARO wants a 'time' column
    ranked_metrics = baro(data, inc.inject_time, dataset=f"{inc.suite}-{inc.system}",
                      dk_select_useful=True)["ranks"]    
    svc = service_of_columns(inc, ranked_metrics)          # metric -> service
    ranking = list(dict.fromkeys(svc[m] for m in ranked_metrics))  # services, best first

    truth = inc.root_cause_service
    rows.append(dict(case=case_id, suite=inc.suite, system=inc.system, fault=inc.fault, method="baro",
                     rank=ranking.index(truth) + 1 if truth in ranking else None,
                     **{"AC@1": ac_at_k(ranking, truth, 1), "AC@3": ac_at_k(ranking, truth, 3),
                        "Avg@5": avg_at_k(ranking, truth)}))
    if i % 10 == 0:
        print(f"{i}/{len(cases)} cases done")

df = pd.DataFrame(rows)
out = Path(f"experiments/baro_dk_{split}.csv")
df.to_csv(out, index=False)
print(df[["AC@1", "AC@3", "Avg@5"]].mean().round(2))
print("Saved ->", out)