"""Functiile comune ale echipei (Omul 4): jurnalul de evenimente si setarile."""

import json
import threading
from datetime import datetime
from pathlib import Path

# Folderul data/ sta in radacina proiectului, oricare ar fi folderul din care pornim
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
EVENTS_FILE = DATA_DIR / "events.jsonl"
SETTINGS_FILE = DATA_DIR / "settings.json"

DEFAULT_HOSTS = ["google.com", "wikipedia.org", "github.com", "utcluj.ro", "cloudflare.com"]
DEFAULT_SETTINGS = {
    "protection_on": True,
    "cert_hosts": DEFAULT_HOSTS,
    "dns_domains": DEFAULT_HOSTS,
    "demo_mode": False,
    # site-urile frecvente din istoricul browserului intra in verificarea DNS;
    # se pastreaza local doar domeniul si numarul de vizite. false = dezactivat
    "use_history": True,
}

# Mai multe thread-uri scriu in acelasi timp; Lock-ul le pune la rand,
# ca doua linii sa nu se amestece in fisier
_lock = threading.Lock()


def log_event(source, type, message, ssid=None, bssid=None):
    """Adauga un eveniment (un JSON pe linie) in data/events.jsonl."""
    event = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "source": source,
        "type": type,
        "message": message,
        "ssid": ssid,
        "bssid": bssid,
    }
    with _lock:
        DATA_DIR.mkdir(exist_ok=True)
        with open(EVENTS_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event


def read_events():
    """Intoarce lista evenimentelor, sarind peste liniile stricate."""
    if not EVENTS_FILE.exists():
        return []
    events = []
    with open(EVENTS_FILE, encoding="utf-8", errors="ignore") as f:
        for line in f:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                events.append(event)
    return events


def load_settings():
    """Citeste data/settings.json; ce lipseste primeste valoarea implicita."""
    settings = json.loads(json.dumps(DEFAULT_SETTINGS))  # copie separata
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            settings.update(json.load(f))
    except (OSError, ValueError):
        pass
    return settings


def save_settings(settings):
    """Scrie setarile in data/settings.json."""
    with _lock:
        DATA_DIR.mkdir(exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
