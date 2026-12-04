"""Simulatorul pentru demo (Omul 3, branch feature/checks).

Totul ruleaza doar local. Orice mesaj de simulare incepe cu "[SIMULARE]".
"""


def generate_cert():
    """Creeaza certificatul self-signed pentru localhost, in demo/."""
    raise NotImplementedError


def run_fake_server(port=8443):
    """Porneste serverul HTTPS local, doar pe 127.0.0.1."""
    raise NotImplementedError


def simulate_evil_twin():
    """Pune demo_mode pe true si scrie un wifi_open_clone marcat [SIMULARE]."""
    raise NotImplementedError
