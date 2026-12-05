"""Detectarea clonei (Omul 2, branch feature/detector).

Evenimente: source "wifi", type "wifi_duplicate", "wifi_open_clone"
sau "wifi_fingerprint_mismatch".
"""

from fingerprint import load_known
import time


def analyze_nearby(networks):
    """Lista problemelor gasite in retelele din jur."""
    known = load_known()
    problems = []
    for network in networks:
        ssid = network["ssid"]
        bssid = network["bssid"].lower()
        auth = network["auth"]
        encryption = network["encryption"]

        if ssid not in known:
            continue
        profile = known[ssid]

        # verificare clona fara parola
        if auth.lower() == "open" and profile["auth"].lower() != "open":
            problems.append(
                {
                    "source": "wifi",
                    "type": "wifi_open_clone",
                    "message": f"Posibila clona neprotejata a retelei {ssid}.",
                    "ssid": ssid,
                    "bssid": bssid,
                }
            )
        # verificare daca bbsidul este necunoscut
        elif (
            bssid not in profile["bssids"]
            and auth == profile["auth"]
            and encryption == profile["encryption"]
        ):
            problems.append(
                {
                    "source": "wifi",
                    "type": "wifi_duplicate",
                    "message": f"BSSID necunoscut pentru retaua {ssid}.",
                    "ssid": ssid,
                    "bssid": bssid,
                }
            )
    return problems


def check_current(network):
    """Intoarce {"trusted": True/False/None, "reasons": [...]} (None = necunoscuta)."""
    known = load_known()
    reasons = []

    # exista conexiune?
    if not network:
        return {"trusted": None, "reasons": []}
    ssid = network["ssid"]
    bssid = network["bssid"].lower()
    auth = network["auth"]
    encryption = network["encryption"]

    # retea memorata?
    if ssid not in known:
        return {"trusted": None, "reasons": []}
    profile = known[ssid]

    # bssid
    if bssid not in profile["bssids"]:
        reasons.append("BSSID necunoscut.")

    # autentificare
    if auth != profile["auth"]:
        reasons.append("Metoda de criptare este diferita.")

    # Criptare
    if encryption != profile["encryption"]:
        reasons.append("Metoda de criptare este diferita.")

    if reasons:
        return {"trusted": False, "reasons": reasons}
    return {"trusted": True, "reasons": []}


def watch(interval=5):
    """Bucla de scanare si analiza; aceeasi alerta cel mult o data pe minut."""
    from wifi_scanner import scan_networks, current_connection
    from common import log_event

    last_alerts = {}
    while True:
        networks = scan_networks()
        problems = analyze_nearby(networks)
        current = current_connection()
        result = check_current(current)
        if result["trusted"] is False:
            problems.append(
                {
                    "source": "wifi",
                    "type": "wifi_fingerprint_mismatch",
                    "message": "; ".join(result["reasons"]),
                    "ssid": current["ssid"],
                    "bssid": current["bssid"].lower(),
                }
            )
        for problem in problems:
            key = (
                problem["type"],
                problem["ssid"],
                problem["bssid"],
            )
            now = time.monotonic()

            if key not in last_alerts or now - last_alerts[key] >= 60:
                log_event(
                    source=problem["source"],
                    type=problem["type"],
                    message=problem["message"],
                    ssid=problem["ssid"],
                    bssid=problem["bssid"],
                )
                last_alerts[key] = now
        time.sleep(interval)


# teste
if __name__ == "__main__":
    from pathlib import Path
    from tempfile import TemporaryDirectory
    import fingerprint

    with TemporaryDirectory() as temp_dir:
        fingerprint.KNOWN_FILE = Path(temp_dir) / "known_wifi.json"

        legitimate = {
            "ssid": "PoliHack_WiFi",
            "bssid": "AA:BB:CC:11:22:33",
            "auth": "WPA2-Personal",
            "encryption": "CCMP",
            "signal": 85,
            "channel": 6,
        }

        open_clone = {
            "ssid": "PoliHack_WiFi",
            "bssid": "AA:BB:CC:99:99:01",
            "auth": "Open",
            "encryption": "None",
            "signal": 95,
            "channel": 6,
        }

        duplicate = {
            "ssid": "PoliHack_WiFi",
            "bssid": "AA:BB:CC:99:99:02",
            "auth": "WPA2-Personal",
            "encryption": "CCMP",
            "signal": 90,
            "channel": 11,
        }

        unknown = {
            "ssid": "Restaurant_WiFi",
            "bssid": "AA:BB:CC:55:55:55",
            "auth": "Open",
            "encryption": "None",
            "signal": 70,
            "channel": 1,
        }

        # Memoram reteaua legitima
        fingerprint.learn(legitimate)

        # TEST 1
        print("\nTEST 1 - Retea legitima")
        result = analyze_nearby([legitimate])
        assert result == []
        print(result)
        print("PASS")

        # TEST 2
        print("\nTEST 2 - Clona Open")
        result = analyze_nearby([open_clone])
        assert len(result) == 1
        assert result[0]["type"] == "wifi_open_clone"
        print(result)
        print("PASS")

        # TEST 3
        print("\nTEST 3 - BSSID necunoscut")
        result = analyze_nearby([duplicate])
        assert len(result) == 1
        assert result[0]["type"] == "wifi_duplicate"
        print(result)
        print("PASS")

        # TEST 4
        print("\nTEST 4 - Retea necunoscuta")
        result = analyze_nearby([unknown])
        assert result == []
        print(result)
        print("PASS")

        # TEST 5
        print("\nTEST 5 - Scanare completa")
        result = analyze_nearby(
            [
                legitimate,
                open_clone,
                duplicate,
                unknown,
            ]
        )

        assert len(result) == 2

        for problem in result:
            print(problem["type"], "-", problem["message"])

        assert {problem["type"] for problem in result} == {
            "wifi_open_clone",
            "wifi_duplicate",
        }

        print("PASS")

        print("\nTOATE CELE 5 TESTE AU TRECUT!")
