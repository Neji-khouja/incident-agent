"""Turn one case into a short text report for the LLM. Never includes the answer.
an LLM can't read 70 metrics × 1,400 time points plus hundreds of thousands of log lines. The pack turns one case into a one-page report (about 1,000 characters) with only what matters. The LLM reads that in step 4 and picks the root cause.

The report contains:

Metrics: the 5 services that changed most (your baseline's shortlist), with their top changed metrics.
Logs: for those 5, the share of error lines before → after the fault, plus one example message.
Traces: p95 response time and error rate before → after, plus who calls whom. That last part addresses the "neighbour vs. real cause" problem.

It never contains the answer: no case name, no root-cause column."""
import duckdb

from incident_agent.baselines.naive import service_of_columns, shift_scores
from incident_agent.data.loader import load_metrics
from incident_agent.data.schema import Incident

ERROR_WORDS = "error|exception|fail|timeout|refused"
OK_CODES = ("0", "200", "OK", "")


def _q(sql: str):
    """Run a SQL query with DuckDB (works on old and new versions)."""
    return duckdb.connect().execute(sql)


def _to_seconds(value: int) -> float:
    """Divider that turns a timestamp of unknown unit into seconds."""
    v = abs(int(value))
    return 1e9 if v > 1e17 else 1e6 if v > 1e14 else 1e3 if v > 1e11 else 1


def metric_section(inc: Incident, top_services: int = 5, per_service: int = 3) -> tuple[str, list[str]]:
    m = load_metrics(inc)
    z = shift_scores(m, inc.inject_time)
    svc = service_of_columns(inc, list(m.columns))
    ranking = z.groupby(svc).max().sort_values(ascending=False)
    candidates = list(ranking.index[:top_services])
    before, after = m[m.index < inc.inject_time], m[m.index >= inc.inject_time]

    lines = ["## Metrics: services ranked by how much their numbers changed (most first)",
             "Format: metric: normal average -> average after the alert (peak after)"]
    for s in candidates:
        lines.append(f"- {s}")
        for c in z[svc == s].sort_values(ascending=False).head(per_service).index:
            lines.append(f"    {c}: {before[c].mean():.3g} -> {after[c].mean():.3g} (peak {after[c].max():.3g})")
    return "\n".join(lines), candidates


def log_section(inc: Incident, candidates: list[str]) -> str:
    if not inc.has_logs:
        return "## Logs\nNo logs recorded for this case."
    p = inc.logs_path.as_posix()
    unit = _to_seconds(_q(f"SELECT min(timestamp) FROM '{p}'").fetchone()[0])
    df = _q(f"""
        SELECT container_name,
               timestamp / {unit} >= {inc.inject_time} AS after,
               count(*) AS n,
               sum(CASE WHEN regexp_matches(lower(message), '{ERROR_WORDS}') THEN 1 ELSE 0 END) AS err
        FROM '{p}' GROUP BY 1, 2""").df()
    lines = ["## Logs: error-like lines / all lines, before -> after the alert"]
    for s in candidates:
        rows = df[df.container_name.str.contains(s, regex=False)]
        b, a = rows[~rows.after], rows[rows.after]
        sample = _q(f"""
            SELECT message FROM '{p}'
            WHERE container_name LIKE '%{s}%' AND timestamp / {unit} >= {inc.inject_time}
              AND regexp_matches(lower(message), '{ERROR_WORDS}')
            LIMIT 1""").fetchone()
        example = f' e.g. "{sample[0][:120]}"' if sample else ""
        lines.append(f"- {s}: {int(b.err.sum())}/{int(b.n.sum())} -> {int(a.err.sum())}/{int(a.n.sum())}{example}")
    return "\n".join(lines)


def trace_section(inc: Incident, candidates: list[str]) -> str:
    if not inc.has_traces:
        return "## Traces\nNo traces recorded for this case."
    p = inc.traces_path.as_posix()
    # the "time" column is only a clock string ("13:23"); startTimeMillis is a real timestamp
    unit = _to_seconds(_q(f"SELECT min(startTimeMillis) FROM '{p}'").fetchone()[0])
    ok = ", ".join(f"'{c}'" for c in OK_CODES)
    df = _q(f"""
        SELECT serviceName AS svc, startTimeMillis / {unit} >= {inc.inject_time} AS after,
               quantile_cont(duration, 0.95) AS p95,
               avg(CASE WHEN coalesce(CAST(statusCode AS VARCHAR), '') NOT IN ({ok}) THEN 1 ELSE 0 END) AS err
        FROM '{p}' GROUP BY 1, 2""").df()
    lines = ["## Traces: p95 duration and error rate, before -> after the alert"]
    for s in candidates:
        b, a = df[(df.svc == s) & ~df.after], df[(df.svc == s) & df.after]
        if b.empty or a.empty:
            continue
        lines.append(f"- {s}: p95 {b.p95.iloc[0]:.0f} -> {a.p95.iloc[0]:.0f}, "
                     f"errors {b.err.iloc[0]:.0%} -> {a.err.iloc[0]:.0%}")
    edges = _q(f"""
        SELECT DISTINCT p.serviceName AS caller, c.serviceName AS callee
        FROM '{p}' c JOIN '{p}' p ON c.parentSpanID = p.spanID
        WHERE p.serviceName <> c.serviceName""").df()
    if not edges.empty:
        lines.append("Who calls whom: " + "; ".join(f"{r.caller} -> {r.callee}" for r in edges.itertuples()))
    return "\n".join(lines)


def build_pack(inc: Incident) -> tuple[str, list[str]]:
    """Return (report text, candidate services). The report hides the true answer."""
    metrics_text, candidates = metric_section(inc)
    parts = [f"# Incident report (system: {inc.system}). An alert fired; find the root-cause service.",
             metrics_text, log_section(inc, candidates), trace_section(inc, candidates)]
    return "\n\n".join(parts), candidates