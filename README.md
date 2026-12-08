# incident-agent

LLM agent for root-cause analysis of microservice incidents.

> Headline result, architecture diagram and demo GIF: coming soon.

## Results

Root-cause service ranking on 48 incidents. AC@k is the share of cases where the true cause is in the top k.

| Method | AC@1 | AC@3 | Avg@5 |
|---|---|---|---|
| Random | 0.10 | 0.25 | 0.26 |
| BARO | 0.08 | 0.96 | 0.78 |
| Most anomalous metric | 0.62 | 0.88 | 0.85 |
| LLM (gpt-oss-120b), 1 answer, earlier prompt | 0.81 | 0.98 | 0.93 |
| LLM (gpt-oss-120b), 3-answer vote | 0.92 | 0.98 | 0.96 |

All numbers are on the dev split; the final test on Train Ticket hasn't been run yet.

## Layout

| Path | Purpose |
|---|---|
| `configs/` | model, budget and split configs (YAML) |
| `data/` | gitignored; `scripts/download.py` fetches it |
| `notebooks/` | exploration only, numbered, no logic inside |
| `src/incident_agent/` | package: data loaders, evidence tools, MCP server, agent, baselines, eval |
| `training/` | fine-tuning data and Kaggle notebook |
| `experiments/` | MLflow runs and result tables |
| `demo/` | docker-compose services, fault injection, UI |
| `tests/` | unit tests for tools, schema, metrics |
| `docs/` | report, error types, model card |

## Quick start

```bash
make sync      # install with uv
make data      # download datasets into data/
make test      # run unit tests
```
