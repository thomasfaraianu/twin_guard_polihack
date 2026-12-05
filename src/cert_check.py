import ssl
import hashlib
import socket
from pathlib import Path
from urllib.parse import urlsplit
import json
import time
from src.common import log_event, load_settings

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

KNOWN_CERTS_FILE = DATA_DIR / "known_certs.json"


def get_cert(host, port=443):

    certificate = ssl.get_server_certificate((host, port))
    certificate_der = ssl.PEM_cert_to_DER_cert(certificate)
    fingerprint = hashlib.sha256(certificate_der).hexdigest()

    return fingerprint


def is_valid(host, port=443):

    context = ssl.create_default_context()

    try:

        with socket.create_connection((host, port), timeout=10) as connection:

            with context.wrap_socket(connection, server_hostname=host):
                return True, None

    except (ssl.SSLError, OSError, TimeoutError) as error:
        return False, str(error)


def learn_certs(hosts):

    if KNOWN_CERTS_FILE.exists():
        with open(KNOWN_CERTS_FILE, "r", encoding="utf-8") as file:
            known_certs = json.load(file)
    else:
        known_certs = {}

    for entry in hosts:

        parsed = urlsplit("//" + entry)
        host = parsed.hostname
        port = parsed.port or 443

        try:
            valid, reason = is_valid(host, port)

            if not valid:
                print(f"{entry}: certificat invalid!")
                print("Motiv:", reason)
                continue

            fingerprint = get_cert(host, port)

            if entry not in known_certs:
                known_certs[entry] = []

            if fingerprint not in known_certs[entry]:
                known_certs[entry].append(fingerprint)

            print(f"{entry}: certificat memorat.")

        except Exception as error:
            print(f"Eroare pentru {entry}: {error}")

    DATA_DIR.mkdir(exist_ok=True)

    with open(KNOWN_CERTS_FILE, "w", encoding="utf-8") as file:
        json.dump(known_certs, file, indent=4)

    print("Certificatele au fost salvate.")


_last_alerts = {}


def check_certs(hosts):

    if KNOWN_CERTS_FILE.exists():
        with open(KNOWN_CERTS_FILE, "r", encoding="utf-8") as file:
            known_certs = json.load(file)
    else:
        known_certs = {}

    for entry in hosts:

        parsed = urlsplit("//" + entry)
        host = parsed.hostname
        port = parsed.port or 443

        try:

            valid, reason = is_valid(host, port)

            if not valid:
                print(f"[ALERTA] Certificat invalid pentru {host}")

                now = time.time()
                _last_alert = _last_alerts.get(entry, 0)

                if now - _last_alerts.get(host, 0) >= 60:
                    log_event(
                        source="cert",
                        type="cert_mismatch",
                        message=f"Certificat invalid pentru {entry}: {reason}",
                    )
                    _last_alerts[entry] = now

                continue

            fingerprint = get_cert(host, port)

            saved_fingerprints = known_certs.get(entry, [])

            if fingerprint in known_certs.get(host, []):
                print(f"[OK] {host}: certificat cunoscut.")
            else:
                print(f"[AVERTIZARE] {host}: certificat nou!")

        except Exception as error:
            print(f"Eroare la {host}: {error}")


def watch(interval=30):

    print("TwinGuard monitorizare pornita.")

    while True:

        settings = load_settings()
        hosts = settings.get("cert_hosts", [])

        if hosts:
            print("\nVerificam certificatele...")
            check_certs(hosts)

        else:
            print("Nu exista servere configurate.")

        time.sleep(interval)
