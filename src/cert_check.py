"""Verificarea certificatelor (Omul 3, branch feature/checks).

Evenimente: source "cert", type "cert_mismatch". Amprente in data/known_certs.json.
"""


def get_cert(host, port=443):
    """Amprenta SHA-256 a certificatului (DER)."""
    raise NotImplementedError


def is_valid(host, port=443):
    """True daca certificatul e valid pentru acel nume, altfel False cu motivul."""
    raise NotImplementedError


def learn_certs(hosts):
    """Salveaza amprentele, pe o retea de incredere."""
    raise NotImplementedError


def check_certs(hosts):
    """Lista problemelor de certificat."""
    raise NotImplementedError


def watch(interval=30):
    """Bucla care scrie cert_mismatch."""
    raise NotImplementedError
