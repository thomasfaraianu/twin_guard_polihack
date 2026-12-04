"""Detectarea clonei (Omul 2, branch feature/detector).

Evenimente: source "wifi", type "wifi_duplicate", "wifi_open_clone"
sau "wifi_fingerprint_mismatch".
"""


def analyze_nearby(networks):
    """Lista problemelor gasite in retelele din jur."""
    raise NotImplementedError


def check_current(network):
    """Intoarce {"trusted": True/False/None, "reasons": [...]} (None = necunoscuta)."""
    raise NotImplementedError


def watch(interval=5):
    """Bucla de scanare si analiza; aceeasi alerta cel mult o data pe minut."""
    raise NotImplementedError
