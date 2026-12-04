"""Amprenta retelelor de incredere (Omul 2, branch feature/detector).

Salvate in data/known_wifi.json.
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
KNOWN_FILE = BASE_DIR / "data" / "known_wifi.json"


def learn(network):
    """Salveaza amprenta unei retele; un BSSID nou se adauga la lista existenta."""
    known=load_known()
    ssid=ntwork["ssid"]
    bssid=network["bssid"].lower()
    auth=network["auth"]
    encryption=network["encryption"]
    channel=network["channel"]
    
    if ssid not in known:
        known[ssid]={
            "bssid":[bssid],
            "auth":auth,
            "encryption":encryption,
            "channels":[channel]
        }
    else:
        profike=known[ssid]
        if profile["auth"]!=auth or profile["encryption"]!=encryption:
            raise ValueError("Securitatea nu corespune profilului salvat.")
        if bssid not in profile["bssid"]:
            profile["bssid"].append(bssid)
        if channel not in profile["channels"]:
            profile["channels"].append(channel)
    save_known(known)


def forget(ssid):
    """Sterge o retea din lista."""
    raise NotImplementedError


def load_known():
    """Intoarce retelele de incredere."""
    if not KNOWN_FILE.exists():
        return {}
    with open(KNOWN_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_known(networks):
    """Salveaza lista retelelor de incredere"""
    KNOWN_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(KNOWN_FILE, "w", encoding="utf-8") as file:
        json.dump(networks, file, indent=4, ensure_ascii=False)


if __name__ == "__main__":
    print("Retele cunoscute:")
    print(load_known())
