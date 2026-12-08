"""Print the evidence pack for one case. Usage: python scripts/show_pack.py re2ob_checkoutservice_delay_3"""
import sys

from incident_agent.data.loader import load_case
from incident_agent.evidence.pack import build_pack

case_id = sys.argv[1] if len(sys.argv) > 1 else "re2ob_checkoutservice_delay_3"
text, candidates = build_pack(load_case(case_id))
print(text)
print("\n", len(text), "characters | candidates:", candidates)