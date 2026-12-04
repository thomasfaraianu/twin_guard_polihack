"""Scanner Wi-Fi (Omul 1, branch feature/scanner).

Fiecare retea este un dictionar cu: ssid, bssid (litere mici), auth, encryption,
signal (int, procent), channel (int). Modulul doar intoarce date, nu scrie evenimente.
"""


def scan_networks():
    """Lista retelelor din jur, cate un dictionar pentru fiecare BSSID."""
    raise NotImplementedError


def current_connection():
    """Reteaua la care sunt conectat acum (aceleasi chei) sau None."""
    raise NotImplementedError


def load_fake_scan(path):
    """Aceeasi lista, citita dintr-un fisier JSON (demo fara Wi-Fi)."""
    raise NotImplementedError
