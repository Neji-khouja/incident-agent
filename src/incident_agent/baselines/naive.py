import random

import pandas as pd

from incident_agent.data.loader import load_index, load_metrics
from incident_agent.data.schema import Incident


def service_of_columns(inc: Incident, columns: list[str]) -> pd.Series:
    """Map each metric column ({service}_{metric}) to its service name."""
    idx = load_index()
    known = sorted(idx.loc[idx["system"] == inc.system, "root_cause_service"].unique(), key=len, reverse=True)

    def svc(col: str) -> str:
        return next((s for s in known if col.startswith(s + "_")), col.partition("_")[0])

    return pd.Series({c: svc(c).replace("-db", "") for c in columns})

def shift_scores(m: pd.DataFrame, inject_time: int) -> pd.Series:
    """How far each metric moved after the fault, in units of its normal variation."""
    normal, faulty = m[m.index < inject_time], m[m.index >= inject_time]
    sd = normal.std().fillna(0) + 1e-6 * normal.mean().abs() + 1e-9
    return ((faulty.mean() - normal.mean()).abs() / sd).fillna(0)


def most_anomalous(inc: Incident) -> list[str]:
    """Rank services by their most-changed metric."""
    m = load_metrics(inc)
    z = shift_scores(m, inc.inject_time)
    svc = service_of_columns(inc, list(m.columns))
    return list(z.groupby(svc).max().sort_values(ascending=False).index)


def random_ranking(inc: Incident, seed: int = 0) -> list[str]:
    """Random order of the services: the floor any method must beat."""
    services = sorted(service_of_columns(inc, list(load_metrics(inc).columns)).unique())
    random.Random(f"{seed}-{inc.case_id}").shuffle(services)
    return services