"""Scanner Wi-Fi (Omul 1, branch feature/scanner)."""

import subprocess
import locale
import re
import ctypes
import json
import time

# cat asteptam dupa ce cerem o scanare noua, ca Windows sa termine
SCAN_WAIT_SECONDS = 4


def request_scan():
    """Cere Windows-ului sa caute din nou retelele (functia WlanScan).

    Cand esti conectat, netsh arata doar o lista veche, deseori numai reteaua ta,
    deci o clona aparuta intre timp nu s-ar vedea. Intoarce True daca a reusit.
    """

    class Guid(ctypes.Structure):
        _fields_ = [("data", ctypes.c_ubyte * 16)]

    class Interface(ctypes.Structure):
        _fields_ = [
            ("guid", Guid),
            ("description", ctypes.c_wchar * 256),
            ("state", ctypes.c_uint),
        ]

    class InterfaceList(ctypes.Structure):
        _fields_ = [
            ("count", ctypes.c_uint32),
            ("index", ctypes.c_uint32),
            ("items", Interface * 1),
        ]

    try:
        api = ctypes.WinDLL("wlanapi")
        handle = ctypes.c_void_p()
        version = ctypes.c_uint32()
        if api.WlanOpenHandle(2, None, ctypes.byref(version), ctypes.byref(handle)):
            return False
        try:
            found = ctypes.POINTER(InterfaceList)()
            if api.WlanEnumInterfaces(handle, None, ctypes.byref(found)):
                return False
            try:
                count = found.contents.count
                items = ctypes.cast(
                    ctypes.byref(found.contents.items),
                    ctypes.POINTER(Interface * count),
                ).contents
                # fiecare placa Wi-Fi primeste cererea; 0 inseamna reusit
                results = [
                    api.WlanScan(handle, ctypes.byref(item.guid), None, None, None)
                    for item in items
                ]
                return 0 in results
            finally:
                api.WlanFreeMemory(found)
        finally:
            api.WlanCloseHandle(handle, None)
    except (OSError, AttributeError):
        return False  # nu e Windows sau nu exista Wi-Fi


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
    if request_scan():
        time.sleep(SCAN_WAIT_SECONDS)
    # daca cererea esueaza, citim lista pe care o are deja Windows
    output = run_command(["netsh", "wlan", "show", "networks", "mode=bssid"])
    networks = []
    ssid = ""
    auth = ""
    encryption = ""
    current = None

    for line in output.splitlines():
        line = line.strip()
        if ":" not in line:
            continue

        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip()

        if re.fullmatch(r"ssid\s+\d+", key):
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
