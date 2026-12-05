"""Amprenta retelelor de incredere (Omul 2, branch feature/detector).

Salvate in data/known_wifi.json.
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
KNOWN_FILE = BASE_DIR / "data" / "known_wifi.json"


def learn(network):
    """Salveaza amprenta unei retele; un BSSID nou se adauga la lista existenta."""
    known = load_known()
    ssid = network["ssid"]
    bssid = network["bssid"].lower()
    auth = network["auth"]
    encryption = network["encryption"]
    channel = network["channel"]

    if ssid not in known:
        known[ssid] = {
            "bssids": [bssid],
            "auth": auth,
            "encryption": encryption,
            "channels": [channel],
        }
    else:
        profile = known[ssid]
        if profile["auth"] != auth or profile["encryption"] != encryption:
            raise ValueError("Securitatea nu corespune profilului salvat.")
        if bssid not in profile["bssids"]:
            profile["bssids"].append(bssid)
        if channel not in profile["channels"]:
            profile["channels"].append(channel)
    save_known(known)


def forget(ssid):
    """Sterge o retea din lista."""
    known = load_known()
    if ssid in known:
        del known[ssid]
        save_known(known)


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
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as temp_dir:
        KNOWN_FILE = Path(temp_dir) / "known_wifi.json"

        network1 = {
            "ssid": "PoliHack_WiFi",
            "bssid": "AA:BB:CC:11:22:33",
            "auth": "WPA2-Personal",
            "encryption": "CCMP",
            "signal": 85,
            "channel": 6,
        }

        network2 = {
            "ssid": "PoliHack_WiFi",
            "bssid": "AA:BB:CC:11:22:44",
            "auth": "WPA2-Personal",
            "encryption": "CCMP",
            "signal": 70,
            "channel": 11,
        }

        fake_network = {
            "ssid": "PoliHack_WiFi",
            "bssid": "AA:BB:CC:99:99:99",
            "auth": "Open",
            "encryption": "None",
            "signal": 95,
            "channel": 6,
        }

        # TEST 1 - Adaugarea unei retele noi
        print("\nTEST 1 - Adaugarea unei retele noi")
        learn(network1)
        assert "PoliHack_WiFi" in load_known()
        print(json.dumps(load_known(), indent=4))
        print("PASS")

        # TEST 2 - Adaugarea unui BSSID suplimentar
        print("\nTEST 2 - Adaugarea unui BSSID suplimentar")
        learn(network2)
        assert len(load_known()["PoliHack_WiFi"]["bssids"]) == 2
        print(json.dumps(load_known(), indent=4))
        print("PASS")

        # TEST 3 - Prevenirea duplicatelor
        print("\nTEST 3 - Prevenirea duplicatelor")
        learn(network1)
        assert len(load_known()["PoliHack_WiFi"]["bssids"]) == 2
        assert len(load_known()["PoliHack_WiFi"]["channels"]) == 2
        print("PASS")

        # TEST 4 - Respingerea securitatii diferite
        print("\nTEST 4 - Respingerea securitatii diferite")
        previous = load_known()

        try:
            learn(fake_network)
        except ValueError as error:
            print("Retea respinsa:", error)
        else:
            raise AssertionError("Reteaua trebuia respinsa!")

        assert load_known() == previous
        print("PASS")

        # TEST 5 - Stergerea unei retele
        print("\nTEST 5 - Stergerea unei retele")
        forget("PoliHack_WiFi")
        assert load_known() == {}
        print(load_known())
        print("PASS")

        # TEST 6 - Stergerea unei retele inexistente
        print("\nTEST 6 - Stergerea unei retele inexistente")
        forget("Unknown_WiFi")
        assert load_known() == {}
        print("PASS")

        print("\nTOATE CELE 6 TESTE AU TRECUT!")
