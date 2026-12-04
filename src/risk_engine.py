"""Scorul de risc (Omul 4, branch feature/core)."""

POINTS = {
    "wifi_duplicate": 20,
    "wifi_open_clone": 40,
    "wifi_fingerprint_mismatch": 60,
    "dns_mismatch": 50,
    "cert_mismatch": 80,
    "auto_disconnect": 0,
}

# Evenimentele "grave": ele declanseaza deconectarea
SEVERE = {"wifi_fingerprint_mismatch", "dns_mismatch", "cert_mismatch"}


def risk_score():
    """Suma punctelor tipurilor din ultimele 5 minute, fiecare o data, maximum 100."""
    raise NotImplementedError


def risk_level():
    """"verde" sub 30, "galben" 30-59, "rosu" de la 60."""
    raise NotImplementedError


def current_threats():
    """Evenimentele grave din ultimele 5 minute."""
    raise NotImplementedError
