"""Ask an LLM to name the root-cause service from an evidence pack."""
import json
import os
import re
import time
from collections import Counter
from pathlib import Path

from groq import Groq

# load KEY=value lines from the repo's .env file (variables already set win)
_env = Path(__file__).resolve().parents[3] / ".env"
if _env.exists():
    for _line in _env.read_text(encoding="utf-8-sig").splitlines():
        if "=" in _line and not _line.lstrip().startswith("#"):
            _key, _value = _line.split("=", 1)
            os.environ.setdefault(_key.strip(), _value.strip().strip("\"'"))

MODEL = os.environ.get("LLM_MODEL", "openai/gpt-oss-120b")

SYSTEM_PROMPT = """You are an on-call engineer investigating an incident in a microservice system.
Find the ONE service that CAUSED the incident, not the services that only suffer from it.

How to reason:
1. A service that calls a broken service also looks slow or shows errors. If A calls B
   (see "Who calls whom") and both look bad, B is usually the cause, unless A has its own
   errors, exceptions or resource problems (cpu, mem, disk, socket) that B does not have.
2. Compare each metric to its normal value. A big jump in cpu, mem, disk or socket on one
   service is a strong sign that this service is the cause.
3. New exceptions or errors in a service's own logs are strong clues.
4. Databases, caches, queues and "-external" proxies are rarely the cause.
   Name the application service they belong to instead.

Only answer with services listed in the Metrics section of the report.

Write confidence as a number with digits, for example 0.9.
Answer ONLY with JSON:
{"ranking": ["most likely service", "second", "third"],
 "confidence": 0.0-1.0,
 "reason": "one or two sentences"}"""
_client = None


def ask_llm(report: str, temperature: float = 0.0, retries: int = 3) -> dict:
    global _client
    _client = _client or Groq()  
    for attempt in range(retries):
        try:
            r = _client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "system", "content": SYSTEM_PROMPT},
                          {"role": "user", "content": report}],
                temperature=temperature,
                response_format={"type": "json_object"},
            )
            out = parse_answer(r.choices[0].message.content)
            out["tokens"] = r.usage.total_tokens
            return out
        except Exception as e:  # rate limit or a bad answer: wait and retry
            print(f"  retry {attempt + 1}: {e}")
            time.sleep(20)
    return {"ranking": [], "confidence": 0.0, "reason": "failed", "tokens": 0}


def parse_answer(text: str) -> dict:
    """Pull the JSON object out of the model's reply."""
    data = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
    return {"ranking": [str(s).strip() for s in data.get("ranking", [])],
            "confidence": float(data.get("confidence", 0)),
            "reason": str(data.get("reason", ""))}


def ask_llm_vote(report: str, n: int = 3, temperature: float = 0.7) -> dict:
    """Ask n times and combine. Confidence = share of runs that agree on the #1 answer."""
    answers = [ask_llm(report, temperature=temperature) for _ in range(n)]
    points = Counter()
    for a in answers:
        for pos, svc in enumerate(a["ranking"][:3]):
            points[svc] += 3 - pos                      # #1 = 3 points, #2 = 2, #3 = 1
    ranking = [svc for svc, _ in points.most_common()]
    firsts = [a["ranking"][0] for a in answers if a["ranking"]]
    agreement = firsts.count(ranking[0]) / len(firsts) if firsts else 0.0
    return {"ranking": ranking,
            "confidence": agreement,
            "llm_confidence": sum(a["confidence"] for a in answers) / n,
            "reason": answers[0]["reason"],
            "firsts": firsts,
            "tokens": sum(a["tokens"] for a in answers)}