"""Verificarea DNS (Omul 1, branch feature/scanner)."""

import socket
import ssl
import requests
import ipaddress
import time
import logging
from concurrent.futures import ThreadPoolExecutor
from common import log_event, load_settings
from domains import select_domains
from wifi_scanner import current_connection

# cate domenii verificam in acelasi timp, ca o runda sa ramana de cateva secunde
PARALLEL_CHECKS = 10


def resolve_system(domain):
    """Adresele IPv4 primite prin DNS-ul sistemului."""
    try:
        results = socket.getaddrinfo(domain, None, socket.AF_INET)
        addresses = set()
        for result in results:
            ip = result[4][0]
            addresses.add(ip)
        return addresses
    except socket.gaierror:
        return set()


def resolve_doh(domain):
    """Adresele IPv4 primite prin DNS over HTTPS."""
    urls = ["https://cloudflare-dns.com/dns-query", "https://dns.google/resolve"]
    for url in urls:
        try:
            response = requests.get(
                url,
                params={"name": domain, "type": "A"},
                headers={"Accept": "application/dns-json"},
                timeout=5,
            )
            response.raise_for_status()
            data = response.json()
            status = data.get("Status")

            if status == 3:
                return set(), True
            if status != 0:
                continue

            addresses = set()
            for answer in data.get("Answer", []):
                if answer["type"] == 1:
                    addresses.add(answer["data"])
            return addresses, False
        except (requests.RequestException, ValueError):
            continue
    raise RuntimeError("Serviciile DoH nu sunt disponibile")


def cert_at_ip(domain, ip):
    """Certificatul serverului de la adresa ip, verificat pentru numele domain.

    True = valid, False = certificat fals, None = nu am putut verifica.
    Un site fals poate copia numele si aspectul, dar nu poate obtine un certificat
    valid pentru un domeniu care nu e al lui.
    """
    context = ssl.create_default_context()
    try:
        with socket.create_connection((ip, 443), timeout=5) as connection:
            with context.wrap_socket(connection, server_hostname=domain):
                return True
    except ssl.SSLCertVerificationError:
        return False
    except (ssl.SSLError, OSError):
        return None


def is_public(ip):
    try:
        return ipaddress.ip_address(ip).is_global
    except ValueError:
        return False


def check_domain(domain):
    """Problemele gasite pentru un singur domeniu."""
    try:
        doh_ips, not_found = resolve_doh(domain)
        system_ips = resolve_system(domain)
    except RuntimeError:
        return []  # fara DoH nu avem cu ce compara: nu semnalam nimic

    if not_found and system_ips:
        return [
            {
                "domain": domain,
                "message": f"{domain}: domeniu inexistent, dar reteaua i-a dat o adresa",
            }
        ]
    if not doh_ips:
        return []

    problems = []
    for ip in sorted(system_ips):
        if not is_public(ip):
            problems.append(
                {
                    "domain": domain,
                    "message": f"{domain}: reteaua a dat adresa nepublica {ip}",
                }
            )
    if problems or not system_ips or not system_ips.isdisjoint(doh_ips):
        return problems

    # Adrese publice complet diferite de DoH. La site-urile mari e normal (servere
    # in multe locuri), deci cerem o dovada: certificatul serverului primit de la retea.
    logging.info(f"{domain}: adrese DNS diferite, verific certificatul")
    for ip in sorted(system_ips)[:2]:
        if cert_at_ip(domain, ip) is not False:
            continue
        # Confirmam ca serverul real (de la DoH) are certificat valid. Altfel site-ul
        # e doar configurat gresit si nu dam alarma falsa.
        if any(cert_at_ip(domain, real) is True for real in sorted(doh_ips)[:2]):
            problems.append(
                {
                    "domain": domain,
                    "message": f"{domain}: reteaua trimite catre {ip}, un server cu certificat fals",
                }
            )
            break
    return problems


def check_dns(domains):
    """Lista problemelor gasite; domeniile sunt verificate in paralel."""
    with ThreadPoolExecutor(max_workers=PARALLEL_CHECKS) as pool:
        results = pool.map(check_domain, domains)
    return [problem for found in results for problem in found]


REPEAT_SECONDS = 8


def watch(interval=10):
    """Bucla care scrie dns_mismatch."""
    last_alerts = {}
    while True:
        try:
            settings = load_settings()
            domains = select_domains(settings)
            network = current_connection()
            if network is not None:
                problems = check_dns(domains + ["twinguard-test.invalid"])
                after = current_connection()
                if after and after["bssid"] == network["bssid"]:
                    for problem in problems:
                        key = (network["bssid"], problem["domain"], problem["message"])
                        now = time.monotonic()
                        if key not in last_alerts or now - last_alerts[key] >= REPEAT_SECONDS:
                            log_event(
                                source="dns",
                                type="dns_mismatch",
                                message=problem["message"],
                                ssid=network["ssid"],
                                bssid=network["bssid"],
                            )
                            last_alerts[key] = now
        except Exception as error:  # orice eroare: o afisam, bucla continua
            print(f"[dns_check] eroare: {error!r}")
        time.sleep(interval)
