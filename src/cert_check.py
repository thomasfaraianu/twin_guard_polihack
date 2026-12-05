import ssl
import hashlib
import socket
from pathlib import Path
from urllib.parse import urlsplit
import json
import time
from common import log_event, load_settings

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

KNOWN_CERTS_FILE = DATA_DIR / "known_certs.json"


def get_cert(host, port=443):

    certificate = ssl.get_server_certificate((host, port))
    certificate_der = ssl.PEM_cert_to_DER_cert(certificate)
    fingerprint = hashlib.sha256(certificate_der).hexdigest()

    return fingerprint


def is_valid(host, port=443):
    """True = certificat valid, False = certificat fals (atac),
    None = nu am putut verifica (fara internet, site cazut)."""

    context = ssl.create_default_context()

    try:

        with socket.create_connection((host, port), timeout=10) as connection:

            with context.wrap_socket(connection, server_hostname=host):
                return True, None

    except ssl.SSLCertVerificationError as error:
        return False, error.verify_message or str(error)

    except (ssl.SSLError, OSError) as error:
        return None, str(error)


def current_network_ids():
    """ssid si bssid ale retelei curente, ca evenimentul sa spuna unde s-a intamplat."""
    try:
        from wifi_scanner import current_connection

        network = current_connection()
    except Exception:
        network = None
    if not network:
        return None, None
    return network.get("ssid"), network.get("bssid")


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

            if valid is None:
                print(f"{entry}: nu am putut verifica ({reason})")
                continue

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

    save_known_certs(known_certs)

    print("Certificatele au fost salvate.")


def save_known_certs(known_certs):
    """Scrie amprentele memorate in data/known_certs.json."""
    KNOWN_CERTS_FILE.parent.mkdir(exist_ok=True)

    with open(KNOWN_CERTS_FILE, "w", encoding="utf-8") as file:
        json.dump(known_certs, file, indent=4)


_last_alerts = {}
REPEAT_SECONDS = 8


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

            if valid is None:
                print(f"[INFO] {entry}: nu am putut verifica ({reason})")
                continue

            if not valid:
                print(f"[ALERTA] Certificat invalid pentru {entry}")

                now = time.time()

                if now - _last_alerts.get(entry, 0) >= REPEAT_SECONDS:
                    ssid, bssid = current_network_ids()
                    log_event(
                        source="cert",
                        type="cert_mismatch",
                        message=f"Certificat invalid pentru {entry}: {reason}",
                        ssid=ssid,
                        bssid=bssid,
                    )
                    _last_alerts[entry] = now

                continue

            fingerprint = get_cert(host, port)

            saved_fingerprints = known_certs.get(entry, [])

            if fingerprint in saved_fingerprints:
                print(f"[OK] {entry}: certificat cunoscut.")
            else:
                # e valid, deci il memoram: data viitoare nu mai e nou.
                # Un certificat fals nu ajunge aici, a fost oprit mai sus.
                known_certs[entry] = saved_fingerprints + [fingerprint]
                save_known_certs(known_certs)
                print(f"[NOU] {entry}: certificat valid, memorat.")

        except Exception as error:
            print(f"Eroare la {host}: {error}")


def watch(interval=10):

    print("TwinGuard monitorizare pornita.")

    while True:
        try:
            settings = load_settings()
            hosts = settings.get("cert_hosts", [])

            if hosts:
                print("\nVerificam certificatele...")
                check_certs(hosts)

            else:
                print("Nu exista servere configurate.")

        except Exception as error:
            print(f"[cert_check] eroare: {error!r}")

        time.sleep(interval)
