"""Deconectarea automata (Omul 4, branch feature/core).

Evenimente: source "system", type "auto_disconnect".
"""

import subprocess
import time

from common import load_settings, log_event
from risk_engine import current_threats

CHECK_SECONDS = 3
PAUSE_SECONDS = 30


def get_current_network():
    try:
        from wifi_scanner import current_connection

        return current_connection()
    except Exception:
        return None


def disconnect(reason, ssid=None, bssid=None):
    """Ruleaza netsh wlan disconnect (nu si in demo_mode) si scrie auto_disconnect."""
    message = f"Deconectare: {reason}"
    if load_settings()["demo_mode"]:
        message = "[SIMULARE] " + message
    else:
        try:
            result = subprocess.run(
                ["netsh", "wlan", "disconnect"], capture_output=True, timeout=10
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            print(f"[responder] nu am putut deconecta: {error}")
            return False
        if result.returncode != 0:
            print("[responder] comanda netsh a esuat")
            return False
    log_event("system", "auto_disconnect", message, ssid, bssid)
    print(message)
    return True


def event_key(event):
    return (
        event.get("time"),
        event.get("type"),
        event.get("message"),
        event.get("ssid"),
        event.get("bssid"),
    )


def is_current_network(event):
    network = get_current_network()
    if network is None:
        return True
    for field in ("ssid", "bssid"):
        old, new = event.get(field), network.get(field)
        if old and new and old.lower() != new.lower():
            return False
    return True


def check_threats(seen, last_disconnect, now):
    for event in current_threats():
        key = event_key(event)
        if key in seen:
            continue
        seen.add(key)
        if not load_settings()["protection_on"]:
            continue
        if not is_current_network(event):
            continue
        if last_disconnect is not None and now - last_disconnect < PAUSE_SECONDS:
            continue
        if disconnect(event.get("message"), event.get("ssid"), event.get("bssid")):
            last_disconnect = now
    return last_disconnect


def respond():
    """Bucla care reactioneaza la evenimentele grave noi, cu pauza de 30 s."""
    seen = {event_key(event) for event in current_threats()}
    last_disconnect = None
    print("[responder] supraveghez")
    while True:
        try:
            last_disconnect = check_threats(seen, last_disconnect, time.monotonic())
        except Exception as error:
            print(f"[responder] eroare: {error!r}")
        time.sleep(CHECK_SECONDS)
