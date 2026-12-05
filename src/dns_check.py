"""Verificarea DNS (Omul 1, branch feature/scanner)."""

import socket
import requests
import ipaddress
import time
import logging
from common import DEFAULT_HOSTS, log_event, load_settings
from wifi_scanner import current_connection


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


def check_dns(domains):
    """Lista problemelor gasite."""
    problems = []
    for domain in domains:
        try:
            doh_ips, not_found = resolve_doh(domain)
            system_ips = resolve_system(domain)
        except RuntimeError:
            continue
        if not_found and system_ips:
            problems.append(
                {
                    "domain": domain,
                    "message": f"{domain}: domeniu inexistent, dar reteaua i-a dat o adresa",
                }
            )
        elif doh_ips:
            for ip in system_ips:
                address = ipaddress.ip_address(ip)
                if not address.is_global:
                    problems.append(
                        {
                            "domain": domain,
                            "message": f"{domain}: reteaua a dat adresa nepublica {ip}",
                        }
                    )
            if system_ips and system_ips != doh_ips:
                logging.info(f"{domain}: adrese DNS diferite")
    return problems


REPEAT_SECONDS = 8


def watch(interval=10):
    """Bucla care scrie dns_mismatch."""
    last_alerts = {}
    while True:
        try:
            settings = load_settings()
            domains = settings.get("dns_domains", DEFAULT_HOSTS)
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
