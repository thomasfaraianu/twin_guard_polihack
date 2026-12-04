"""Verificarea DNS (Omul 1, branch feature/scanner).

Evenimente: source "dns", type "dns_mismatch".
"""


def resolve_system(domain):
    """Adresele IPv4 primite prin DNS-ul sistemului."""
    raise NotImplementedError


def resolve_doh(domain):
    """Adresele IPv4 primite prin DNS over HTTPS."""
    raise NotImplementedError


def check_dns(domains):
    """Lista problemelor gasite."""
    raise NotImplementedError


def watch(interval=30):
    """Bucla care scrie dns_mismatch."""
    raise NotImplementedError
