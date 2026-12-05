"""Detectarea clonei (Omul 2, branch feature/detector).

Evenimente: source "wifi", type "wifi_duplicate", "wifi_lookalike",
"wifi_open_clone" sau "wifi_fingerprint_mismatch".
"""

from fingerprint import load_known
import time


def is_open(auth):
    """Verifica daca retaua e deschisa."""
    return (auth or "").strip().lower() in ("open", "deschis")


def simplify_name(ssid):
    """Numele redus la litere si cifre mici, ca sa prindem numele facute sa semene.

    "Ianis's iPhone", "ianis’s iphone" si "Ianiss-iPhone" devin toate "ianissiphone".
    """
    return "".join(c for c in ssid.casefold() if c.isalnum())


def analyze_nearby(networks):
    """Lista problemelor gasite in retelele din jur."""

    known = load_known()
    problems = []

    for network in networks:
        ssid = network["ssid"]
        bssid = network["bssid"].lower()
        auth = network["auth"]

        if ssid not in known:
            # nume aproape identic cu o retea invatata: doar avertisment
            simple = simplify_name(ssid)
            original = next(
                (name for name in known if simple and simplify_name(name) == simple),
                None,
            )
            if original is not None:
                problems.append(
                    {
                        "source": "wifi",
                        "type": "wifi_lookalike",
                        "message": f"Reteaua {ssid} are nume aproape identic cu {original}.",
                        "ssid": ssid,
                        "bssid": bssid,
                    }
                )
            continue

        profile = known[ssid]

        # Verificare clona fara parola
        if is_open(auth) and not is_open(profile["auth"]):
            problems.append(
                {
                    "source": "wifi",
                    "type": "wifi_open_clone",
                    "message": f"Posibila clona neprotejata a retelei {ssid}.",
                    "ssid": ssid,
                    "bssid": bssid,
                }
            )

        # Verificare daca BSSID-ul este necunoscut
        elif bssid not in profile["bssids"]:
            problems.append(
                {
                    "source": "wifi",
                    "type": "wifi_duplicate",
                    "message": f"BSSID necunoscut pentru reteaua {ssid}.",
                    "ssid": ssid,
                    "bssid": bssid,
                }
            )

    return problems


def check_current(network):
    """Intoarce {"trusted": True/False/None, "reasons": [...]} (None = necunoscuta)."""
    known = load_known()
    reasons = []

    # exista conexiune
    if not network:
        return {"trusted": None, "reasons": []}
    ssid = network["ssid"]
    bssid = network["bssid"].lower()
    auth = network["auth"]
    encryption = network["encryption"]

    # retea memorata
    if ssid not in known:
        return {"trusted": None, "reasons": []}
    profile = known[ssid]

    # bssid
    if bssid not in profile["bssids"]:
        reasons.append("BSSID necunoscut.")

    # autentificare
    if auth != profile["auth"]:
        reasons.append("Metoda de autentificare este diferita.")

    # Criptare
    if encryption != profile["encryption"]:
        reasons.append("Metoda de criptare este diferita.")

    if reasons:
        return {"trusted": False, "reasons": reasons}
    return {"trusted": True, "reasons": []}


# o alerta care inca e valabila se rescrie dupa atatea secunde;
# trebuie sa fie mai putin decat fereastra scorului (30 s)
REPEAT_SECONDS = 8


def watch(interval=5):
    """Bucla de scanare si analiza; aceeasi alerta cel mult o data la 8 secunde."""

    from wifi_scanner import scan_networks, current_connection
    from common import log_event

    last_alerts = {}

    while True:
        try:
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

                if key not in last_alerts or now - last_alerts[key] >= REPEAT_SECONDS:
                    log_event(
                        source=problem["source"],
                        type=problem["type"],
                        message=problem["message"],
                        ssid=problem["ssid"],
                        bssid=problem["bssid"],
                    )

                    last_alerts[key] = now

        except Exception as error:
            print(f"[twin_detector] Eroare: {error!r}")

        time.sleep(interval)


# teste
# TESTE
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
        result = analyze_nearby([legitimate, open_clone, duplicate, unknown])

        assert len(result) == 2

        assert {problem["type"] for problem in result} == {
            "wifi_open_clone",
            "wifi_duplicate",
        }

        for problem in result:
            print(problem["type"], "-", problem["message"])

        print("PASS")

        # TEST 6
        print("\nTEST 6 - Conexiune legitima")
        result = check_current(legitimate)
        assert result["trusted"] is True
        assert result["reasons"] == []
        print(result)
        print("PASS")

        # TEST 7
        print("\nTEST 7 - Conectare la o clona Open")
        result = check_current(open_clone)
        assert result["trusted"] is False
        assert len(result["reasons"]) == 3
        print(result)
        print("PASS")

        # TEST 8
        print("\nTEST 8 - Conectare la un BSSID necunoscut")
        result = check_current(duplicate)
        assert result["trusted"] is False
        assert len(result["reasons"]) == 1
        print(result)
        print("PASS")

        # TEST 9
        print("\nTEST 9 - Conectare la un SSID necunoscut")
        result = check_current(unknown)
        assert result["trusted"] is None
        print(result)
        print("PASS")

        # TEST 10
        print("\nTEST 10 - Lipsa conexiunii Wi-Fi")
        result = check_current(None)
        assert result["trusted"] is None
        print(result)
        print("PASS")

        # TEST 11
        print("\nTEST 11 - Clona Deschis")

        romanian_clone = open_clone.copy()
        romanian_clone["auth"] = "Deschis"

        result = analyze_nearby([romanian_clone])
        assert len(result) == 1
        assert result[0]["type"] == "wifi_open_clone"
        print(result)
        print("PASS")

        # TEST 12
        print("\nTEST 12 - BSSID necunoscut cu WPA3")

        wpa3_clone = duplicate.copy()
        wpa3_clone["auth"] = "WPA3-Personal"

        result = analyze_nearby([wpa3_clone])
        assert len(result) == 1
        assert result[0]["type"] == "wifi_duplicate"
        print(result)
        print("PASS")

        # TEST 13
        print("\nTEST 13 - Fara retele trusted")

        fingerprint.forget("PoliHack_WiFi")

        assert fingerprint.load_known() == {}
        assert analyze_nearby([legitimate, open_clone]) == []
        assert check_current(legitimate)["trusted"] is None

        print("PASS")

        print("\nTOATE CELE 13 TESTE AU TRECUT!")
