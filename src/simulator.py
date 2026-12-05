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


def run_fake_server(port=SIMULATOR_PORT):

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

    settings = load_settings()

    settings["demo_mode"] = True

    save_settings(settings)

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
