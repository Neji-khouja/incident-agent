import json
from pathlib import Path

import pytest

from incident_agent.data.loader import DATA_DIR, list_cases, load_case, load_metrics

# The dataset isn't in git, so these tests skip on CI and run on your machine
pytestmark = pytest.mark.skipif(not DATA_DIR.exists(), reason="dataset not downloaded")


def test_index_has_cases():
    assert len(list_cases()) > 0


@pytest.mark.parametrize("suite", ["re1", "re2", "re3"])
def test_load_case(suite):
    inc = load_case(list_cases([suite])[0])
    m = load_metrics(inc)
    assert not m.empty
    assert not m.isna().any().any()
    assert m.index.min() < inc.inject_time < m.index.max()
    assert inc.has_logs == (suite != "re1")


def test_splits_do_not_overlap():
    path = Path("configs/splits.json")
    if not path.exists():
        pytest.skip("run scripts/make_splits.py first")
    s = json.loads(path.read_text())
    train, dev, test = set(s["train"]), set(s["dev"]), set(s["test"])
    assert not (train & dev or train & test or dev & test)