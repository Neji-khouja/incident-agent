"""Score the LLM on a sample of one split.
Usage: python scripts/run_llm.py dev 48 [votes]   (votes=1: single answer, votes=3: majority vote)"""
import json
import random
import sys
import time
from pathlib import Path

import pandas as pd

from incident_agent.agent.llm import MODEL, ask_llm, ask_llm_vote
from incident_agent.data.loader import load_case
from incident_agent.eval.metrics import ac_at_k, avg_at_k
from incident_agent.evidence.pack import build_pack

split = sys.argv[1] if len(sys.argv) > 1 else "dev"
n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
votes = int(sys.argv[3]) if len(sys.argv) > 3 else 1
cases = json.loads(Path("configs/splits.json").read_text())[split]
cases = sorted(random.Random(0).sample(cases, min(n, len(cases)))) 

rows = []
for i, case_id in enumerate(cases, 1):
    inc = load_case(case_id)
    report, candidates = build_pack(inc)
    ans = ask_llm_vote(report, n=votes) if votes > 1 else ask_llm(report)
    ranking, truth = ans["ranking"], inc.root_cause_service
    rows.append(dict(case=case_id, suite=inc.suite, system=inc.system, fault=inc.fault,
                     method=f"llm:{MODEL}:v{votes}", truth=truth, ranking=" > ".join(ranking),
                     rank=ranking.index(truth) + 1 if truth in ranking else None,
                     confidence=ans["confidence"], firsts=" | ".join(ans.get("firsts", [])),
                     tokens=ans["tokens"], reason=ans["reason"],
                     llm_confidence=ans.get("llm_confidence", ans["confidence"]),
                     failed_votes=votes - len(ans.get("firsts", [])) if votes > 1 else 0,
                     **{"AC@1": ac_at_k(ranking, truth, 1), "AC@3": ac_at_k(ranking, truth, 3),
                        "Avg@5": avg_at_k(ranking, truth)}))
    print(f"{i}/{len(cases)} {case_id}: {'OK ' if ranking[:1] == [truth] else 'MISS'} -> {ranking[:3]}")
    time.sleep(12 * votes)  # stay under the free-tier tokens-per-minute limit

df = pd.DataFrame(rows)
out = Path(f"experiments/llm_{split}_v{votes}.csv")
df.to_csv(out, index=False)
print(df[["AC@1", "AC@3", "Avg@5"]].mean().round(2))
print("tokens per case:", int(df.tokens.mean()), "| saved ->", out)

print("\nConfidence cut-off: higher threshold = fewer answers, more of them right")
for t in sorted(df.confidence.unique()):
    ans = df[df.confidence >= t]
    print(f"confidence >= {t:.2f}: answers {len(ans)}/{len(df)} ({len(ans)/len(df):.0%}), accuracy {ans['AC@1'].mean():.2f}")