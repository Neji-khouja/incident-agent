"""Download the RCAEval dataset into the folder the loader reads (data/ is gitignored)."""
from huggingface_hub import snapshot_download

from incident_agent.data.loader import DATA_DIR

snapshot_download(
    repo_id="phamquiluan/RCAEval",
    repo_type="dataset",
    local_dir=DATA_DIR,
)
print("Downloaded to", DATA_DIR)
