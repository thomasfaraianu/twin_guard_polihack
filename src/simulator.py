import ssl
import threading
import time
import socket

from pathlib import Path
from datetime import datetime, timedelta, timezone
from http.server import HTTPServer, SimpleHTTPRequestHandler

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from common import log_event, load_settings, save_settings
from cert_check import check_certs

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

CERT_FILE = DATA_DIR / "fake_cert.pem"
KEY_FILE = DATA_DIR / "fake_key.pem"

SIMULATOR_PORT = 8443


def generate_cert():

    DATA_DIR.mkdir(exist_ok=True)

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])

    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(timezone.utc))
        .not_valid_after(datetime.now(timezone.utc) + timedelta(days=7))
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName("localhost")]), critical=False
        )
        .sign(private_key, hashes.SHA256())
    )

    with open(CERT_FILE, "wb") as file:
        file.write(certificate.public_bytes(serialization.Encoding.PEM))

    with open(KEY_FILE, "wb") as file:
        file.write(
            private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )

    print("[SIMULARE] Certificatul autofirmat a fost generat.")


def make_fake_server(port=SIMULATOR_PORT):
    """Serverul HTTPS cu certificatul fals, doar pe 127.0.0.1, gata de pornit."""

    class FakeHandler(SimpleHTTPRequestHandler):

        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-type", "text/plain")
            self.end_headers()

            self.wfile.write(b"TwinGuard - server HTTPS simulat!")

        def log_message(self, format, *args):
            pass

    server = HTTPServer(("127.0.0.1", port), FakeHandler)

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)

    context.load_cert_chain(certfile=str(CERT_FILE), keyfile=str(KEY_FILE))

    server.socket = context.wrap_socket(server.socket, server_side=True)

    return server


def run_fake_server(port=SIMULATOR_PORT):

    server = make_fake_server(port)

    print(f"[SIMULARE] Server HTTPS pornit la " f"https://localhost:{port}")

    server.serve_forever()


def wait_for_server(host="127.0.0.1", port=SIMULATOR_PORT):

    for attempt in range(20):
        try:
            with socket.create_connection((host, port), timeout=1):
                print("[SIMULARE] Serverul este pregatit.")
                return True

        except OSError:
            time.sleep(0.5)

    print("[EROARE] Serverul nu a putut fi pornit.")
    return False


def test_certificate():

    print("\n========== TEST CERTIFICAT ==========")

    check_certs(["localhost:8443"])

    print("========== TEST FINALIZAT ==========\n")


def simulate_evil_twin():
    # Nu mai porneste modul demonstrativ: alerta scrisa aici (clona fara parola)
    # nu deconecteaza oricum, iar modul demo ar bloca deconectarea reala la
    # atacul cu certificat fals. Modul demo se schimba doar din dashboard.

    # clona simulata copiaza reteaua la care esti conectat acum
    ssid = "Polihack-Echipa"
    try:
        from wifi_scanner import current_connection

        network = current_connection()
        if network and network.get("ssid"):
            ssid = network["ssid"]
    except Exception:
        pass

    log_event(
        source="wifi",
        type="wifi_open_clone",
        message=f"[SIMULARE] {ssid} apare si fara parola.",
        ssid=ssid,
        bssid="de:ad:be:ef:00:01",
    )

    print("[SIMULARE] Evenimentul Evil Twin a fost inregistrat.")


# ==============================================================================
# ATACUL CU CERTIFICAT FALS, PORNIT DIN DASHBOARD
# Atacatorul e simulat (un server local cu certificat fals), dar detectarea si
# deconectarea sunt cele reale: cert_check il verifica la 10 s si scrie
# cert_mismatch, iar responderul deconecteaza laptopul de la reteaua curenta.
# ==============================================================================

ATTACK_HOST = f"localhost:{SIMULATOR_PORT}"
ATTACK_MAX_SECONDS = 45
AFTER_DETECTION_SECONDS = 5

_attack = {"server": None, "deadline": None}
_attack_lock = threading.Lock()


def _set_attack_host(present):
    """Pune sau scoate serverul fals din lista de site-uri verificate."""
    settings = load_settings()
    hosts = [h for h in settings.get("cert_hosts", []) if h != ATTACK_HOST]
    if present:
        hosts.append(ATTACK_HOST)
    settings["cert_hosts"] = hosts
    save_settings(settings)


def _attack_detected(since):
    """True daca cert_check a scris deja alerta pentru serverul fals."""
    from common import read_events

    for event in read_events():
        if event.get("type") != "cert_mismatch":
            continue
        if ATTACK_HOST not in (event.get("message") or ""):
            continue
        try:
            if datetime.fromisoformat(event["time"]) >= since:
                return True
        except (KeyError, TypeError, ValueError):
            continue
    return False


def _watch_attack(server, since):
    """Opreste atacul la scurt timp dupa detectare, sau dupa ATTACK_MAX_SECONDS.

    Altfel, dupa ce te reconectezi, aplicatia te-ar deconecta din nou.
    """
    deadline = time.monotonic() + ATTACK_MAX_SECONDS
    while time.monotonic() < deadline:
        if _attack["server"] is not server:
            return  # oprit manual din dashboard
        if _attack_detected(since):
            time.sleep(AFTER_DETECTION_SECONDS)  # timp pentru responder (3 s)
            break
        time.sleep(1)
    if _attack["server"] is server:
        stop_cert_attack()


def start_cert_attack():
    """Porneste atacatorul fals. Intoarce False daca rula deja.

    Ridica OSError daca portul 8443 e ocupat (de exemplu de simulator.py).
    """
    with _attack_lock:
        if _attack["server"] is not None:
            return False
        if not CERT_FILE.exists() or not KEY_FILE.exists():
            generate_cert()
        server = make_fake_server(SIMULATOR_PORT)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        _set_attack_host(True)
        since = datetime.now().replace(microsecond=0)
        _attack["server"] = server
        _attack["deadline"] = time.monotonic() + ATTACK_MAX_SECONDS
    threading.Thread(target=_watch_attack, args=(server, since), daemon=True).start()
    print(f"[SIMULARE] Atac cu certificat fals pornit pe https://{ATTACK_HOST}")
    return True


def stop_cert_attack():
    """Opreste serverul fals si il scoate din lista de site-uri verificate."""
    with _attack_lock:
        server = _attack["server"]
        _attack["server"] = None
        _attack["deadline"] = None
    _set_attack_host(False)
    if server is not None:
        server.shutdown()
        server.server_close()
        print("[SIMULARE] Atacul cu certificat fals a fost oprit.")


def cert_attack_remaining():
    """Cate secunde mai ruleaza atacul, sau None daca nu ruleaza."""
    deadline = _attack["deadline"]
    if _attack["server"] is None or deadline is None:
        return None
    return max(0, int(deadline - time.monotonic()))


def run_demo():

    print("\n====================================")
    print("       T W I N G U A R D")
    print("       MOD DEMONSTRATIV")
    print("====================================\n")

    generate_cert()

    server_thread = threading.Thread(
        target=run_fake_server, kwargs={"port": SIMULATOR_PORT}, daemon=True
    )

    server_thread.start()

    if not wait_for_server():
        return

    test_certificate()

    simulate_evil_twin()

    print("\n====================================")
    print("       DEMONSTRATIE FINALIZATA")
    print("====================================")
    print("Verifica fisierul data/events.jsonl")
    print("Apasa Ctrl+C pentru oprire.")

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n[SIMULARE] Demonstratia a fost oprita.")


if __name__ == "__main__":
    try:
        run_demo()

    except KeyboardInterrupt:
        print("\n[SIMULARE] Program oprit.")
