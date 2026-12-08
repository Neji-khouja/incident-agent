from RCAEval.e2e import baro
from incident_agent.data.loader import load_case, load_metrics
from incident_agent.baselines.naive import service_of_columns

for case in ["re2ss_orders_mem_1", "re2ob_emailservice_cpu_2", "re3ob_adservice_f4_1"]:
    inc = load_case(case)
    ranks = baro(load_metrics(inc).reset_index(), inc.inject_time)["ranks"][:5]
    svc = service_of_columns(inc, ranks)
    print(case, "| truth:", inc.root_cause_service)
    for r in ranks:
        print("    ", r, "->", svc[r])