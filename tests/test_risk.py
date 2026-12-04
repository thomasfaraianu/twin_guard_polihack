import sys
from datetime import datetime, timedelta
from pathlib import Path

# ii spunem lui Python sa caute modulele in src/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from risk_engine import current_threats, risk_level, risk_score

now = datetime.now().isoformat(timespec="seconds")
old = (datetime.now() - timedelta(hours=1)).isoformat(timespec="seconds")

# notite inventate; nu se scriu in data/
events = [
    {"time": now, "type": "wifi_open_clone"},
    {"time": now, "type": "wifi_open_clone"},
    {"time": now, "type": "dns_mismatch"},
    {"time": old, "type": "cert_mismatch"},
    {"time": "stricat", "type": "cert_mismatch"},
]

score = risk_score(events)
print("Scor:", score)
print("Nivel:", risk_level(score))
print("Pericole grave:", [e["type"] for e in current_threats(events)])