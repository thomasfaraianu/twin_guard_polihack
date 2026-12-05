"""Scorul de risc (Omul 4, branch feature/core)."""

from datetime import datetime, timedelta
from common import read_events

POINTS = {
    "wifi_duplicate": 20,
    "wifi_lookalike": 20,
    "wifi_open_clone": 40,
    "wifi_fingerprint_mismatch": 60,
    "dns_mismatch": 50,
    "cert_mismatch": 80,
    "auto_disconnect": 0,
}

# Evenimentele "grave": ele declanseaza deconectarea
SEVERE = {"wifi_fingerprint_mismatch", "dns_mismatch", "cert_mismatch"}


WINDOW_SECONDS = 30


def recent_events(events=None):
    if events is None:
        events = read_events()
    limit = datetime.now() - timedelta(seconds=WINDOW_SECONDS)
    recent = []
    for event in events:
        try:
            when = datetime.fromisoformat(event["time"])
            if when >= limit:
                recent.append(event)
        except (KeyError, TypeError, ValueError):
            continue
    return recent


def risk_score(events=None):
    """Suma punctelor tipurilor din ultimele 30 de secunde, fiecare o data, maximum 100."""
    types = {event.get("type") for event in recent_events(events)}
    score = sum(POINTS.get(t, 0) for t in types)
    return min(score, 100)


def risk_level(score=None):
    """ "verde" sub 30, "galben" 30-59, "rosu" de la 60."""
    if score is None:
        score = risk_score()
    if score >= 60:
        return "rosu"
    if score >= 30:
        return "galben"
    return "verde"


def current_threats(events=None):
    """Evenimentele grave din ultimele 30 de secunde."""
    return [e for e in recent_events(events) if e.get("type") in SEVERE]
