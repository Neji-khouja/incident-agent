import inspect, pandas as pd
from incident_agent.data import loader

print(loader.__file__)                        # which loader.py is being used
print(inspect.getsource(loader.load_metrics)) # the code actually running

inc = loader.load_case(loader.list_cases(["re2"])[0])
raw = pd.read_parquet(inc.metrics_path)
print("raw:", raw.shape, "| all-empty columns:", raw.columns[raw.isna().all()].tolist())

m = loader.load_metrics(inc)
bad = m.columns[m.isna().any()].tolist()
print("loaded:", m.shape, "| columns still with NaN:", bad)
if bad:
    print(m[bad].dtypes, m[bad].isna().sum())