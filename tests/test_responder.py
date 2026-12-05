import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import responder

settings = {"protection_on": True, "demo_mode": True}
network = {"ssid": "Polihack-Echipa", "bssid": "de:ad:be:ef:00:01"}
threats = []
logged = []


def forbidden(*args, **kwargs):
    raise AssertionError("netsh nu trebuie rulat in test")


# inlocuim functiile reale cu unele false
responder.load_settings = lambda: settings
responder.log_event = lambda *args: logged.append(args)
responder.current_threats = lambda: threats
responder.get_current_network = lambda: network
responder.subprocess.run = forbidden


def event(moment, ssid="Polihack-Echipa"):
    return {
        "time": moment,
        "type": "dns_mismatch",
        "message": "test",
        "ssid": ssid,
        "bssid": network["bssid"],
    }


seen = set()
last = None


def step(name, now):
    global last
    before = len(logged)
    last = responder.check_threats(seen, last, now)
    print(name, "->", "DECONECTEAZA" if len(logged) > before else "nimic")


threats.append(event("1"))
step("1. Pericol nou", 100)
step("2. Acelasi pericol", 103)
threats.append(event("2"))
step("3. Pericol in pauza de 30 s", 120)
threats.append(event("3"))
step("4. Pericol dupa pauza", 220)
threats.append(event("4", "Alta-Retea"))
step("5. Alta retea", 400)
settings["protection_on"] = False
threats.append(event("5"))
step("6. Protectie oprita", 500)
