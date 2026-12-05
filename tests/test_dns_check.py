import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from unittest.mock import patch
import dns_check

# Simulam un raspuns DNS manipulat
with patch("dns_check.resolve_system", return_value={"192.168.1.20"}):
    with patch("dns_check.resolve_doh", return_value=({"142.250.185.46"}, False)):

        print("Test 1 - DNS manipulat:")
        print(dns_check.check_dns(["google.com"]))


# Simulam doua IP-uri publice diferite
with patch("dns_check.resolve_system", return_value={"142.250.185.78"}):
    with patch("dns_check.resolve_doh", return_value=({"142.250.185.46"}, False)):

        print("\nTest 2 - Diferenta legitima:")
        print(dns_check.check_dns(["google.com"]))


# Simulam un raspuns pentru un domeniu inexistent
with patch("dns_check.resolve_system", return_value={"192.168.1.20"}):
    with patch("dns_check.resolve_doh", return_value=(set(), True)):

        print("\nTest 3 - Domeniu inexistent:")
        print(dns_check.check_dns(["twinguard-test.invalid"]))

with patch(
    "dns_check.current_connection",
    return_value={"ssid": "Test-WiFi", "bssid": "aa:bb:cc:11:22:33"},
):
    with patch(
        "dns_check.check_dns",
        return_value=[
            {"domain": "google.com", "message": "Adresa IP nepublica: 192.168.1.20"}
        ],
    ):
        with patch("dns_check.log_event") as alert:
            with patch("dns_check.time.sleep", side_effect=KeyboardInterrupt):

                try:
                    dns_check.watch()
                except KeyboardInterrupt:
                    pass

                print("\nTest 4 - Transmiterea alertei:")
                print(alert.call_args)
