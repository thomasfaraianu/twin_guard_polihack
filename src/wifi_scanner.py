network = {
    "ssid": "Polihack-WiFi",
    "bssid": "aa:bb:cc:11:22:33",
    "auth": "WPA2-Personal",
    "encryption": "CCMP",
    "signal": 85,
    "channel": 6,
}
import subprocess
import locale
import re
import ctypes
import json


def run_command(command):
    encoding = "utf-8"
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding=encoding,
        errors="replace",
        timeout=15,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stdout + result.stderr)

    return result.stdout


def scan_networks():
    """Lista retelelor din jur, cate un dictionar pentru fiecare BSSID."""
    output = run_command(["netsh", "wlan", "show", "networks", "mode=bssid"])
    networks = []
    ssid = ""
    auth = ""
    encryption = ""
    # initializam punctul de acces din lista returnata de Windows
    current = None

    for line in output.splitlines():
        line = line.strip()
        if ":" not in line:
            continue

        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip()

        # daca gasim o retea noua
        if re.fullmatch(r"ssid\s+\d+", key):  # daca e de forma ssid 1#
            ssid = value
            auth = ""
            encryption = ""
            current = None
        elif key in ("authentication", "autentificare"):
            auth = value
        elif key in ("encryption", "criptare"):
            encryption = value
        elif re.fullmatch(r"bssid\s+\d+", key):
            current = {
                "ssid": ssid,
                "bssid": value.lower(),
                "auth": auth,
                "encryption": encryption,
                "signal": None,
                "channel": None,
            }
            networks.append(current)
        elif key in ("signal", "semnal") and current is not None:
            current["signal"] = int(value.replace("%", ""))
        elif key in ("channel", "canal") and current is not None:
            current["channel"] = int(value)

    return networks


def current_connection():
    """Reteaua la care sunt conectat acum (aceleasi chei) sau None."""
    output = run_command(["netsh", "wlan", "show", "interfaces"])
    network = {
        "ssid": None,
        "bssid": None,
        "auth": None,
        "encryption": None,
        "signal": None,
        "channel": None,
    }
    connected = False
    labels = {
        "ssid": "ssid",
        "bssid": "bssid",
        "ap bssid": "bssid",
        "authentication": "auth",
        "autentificare": "auth",
        "cipher": "encryption",
        "criptare": "encryption",
        "cifru": "encryption",
        "signal": "signal",
        "semnal": "signal",
        "channel": "channel",
        "canal": "channel",
    }
    for line in output.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip()
        if key in ("state", "stare"):
            connected = value.lower() in ("connected", "conectat")
            # variabila connected devine true daca este conectat leptopul
        elif key in labels:
            field = labels[key]

            if field == "signal":
                value = int(value.replace("%", ""))

            elif field == "channel":
                value = int(value)

            elif field == "bssid":
                value = value.lower()

            elif field == "auth":
                value = value.split("(")[0].strip()
            network[field] = value
    if not connected or not network["bssid"]:
        return None
    return network


def load_fake_scan(path):
    """Aceeasi lista, citita dintr-un fisier JSON (demo fara Wi-Fi)."""
    with open(path, "r", encoding="utf-8") as file:
        networks = json.load(file)
    return networks
