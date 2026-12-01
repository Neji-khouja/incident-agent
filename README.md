# incident-agent

LLM agent for root-cause analysis of microservice incidents.

> Headline result, architecture diagram and demo GIF: coming soon.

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
