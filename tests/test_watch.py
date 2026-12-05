import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import fingerprint
import twin_detector
import wifi_scanner
import common

legitimate = {
    "ssid": "PoliHack_WiFi",
    "bssid": "aa:bb:cc:11:22:33",
    "auth": "WPA2-Personal",
    "encryption": "CCMP",
    "signal": 85,
    "channel": 6,
}

clone = {
    "ssid": "PoliHack_WiFi",
    "bssid": "aa:bb:cc:99:99:99",
    "auth": "Open",
    "encryption": "None",
    "signal": 95,
    "channel": 6,
}


with TemporaryDirectory() as temp_dir:
    fingerprint.KNOWN_FILE = Path(temp_dir) / "known_wifi.json"
    fingerprint.learn(legitimate)

    # TEST 1 - Detectare si anti-spam
    print("\nTEST 1 - Monitorizare si anti-spam")

    with (
        patch.object(wifi_scanner, "scan_networks", return_value=[clone]),
        patch.object(wifi_scanner, "current_connection", return_value=legitimate),
        patch.object(common, "log_event") as logger,
        patch.object(twin_detector.time, "monotonic", side_effect=[0, 5, 60]),
        patch.object(
            twin_detector.time, "sleep", side_effect=[None, None, KeyboardInterrupt]
        ),
    ):
        try:
            twin_detector.watch()
        except KeyboardInterrupt:
            pass

        assert logger.call_count == 2

        print("Alerte generate:", logger.call_count)
        print("PASS")

    # TEST 2 - Conectare la clona
    print("\nTEST 2 - Conectare la clona")

    with (
        patch.object(wifi_scanner, "scan_networks", return_value=[]),
        patch.object(wifi_scanner, "current_connection", return_value=clone),
        patch.object(common, "log_event") as logger,
        patch.object(twin_detector.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        try:
            twin_detector.watch()
        except KeyboardInterrupt:
            pass

        assert logger.call_count == 1
        assert logger.call_args.kwargs["type"] == "wifi_fingerprint_mismatch"

        print(logger.call_args.kwargs)
        print("PASS")

    # TEST 3 - Recuperare dupa eroare
    print("\nTEST 3 - Recuperare dupa eroarea scannerului")

    with (
        patch.object(
            wifi_scanner,
            "scan_networks",
            side_effect=[RuntimeError("Eroare simulata"), [clone]],
        ),
        patch.object(wifi_scanner, "current_connection", return_value=legitimate),
        patch.object(common, "log_event") as logger,
        patch.object(
            twin_detector.time, "sleep", side_effect=[None, KeyboardInterrupt]
        ),
    ):
        try:
            twin_detector.watch()
        except KeyboardInterrupt:
            pass

        assert logger.call_count == 1
        print("PASS")

    # TEST 4 - Lipsa amenintarilor
    print("\nTEST 4 - Lipsa amenintarilor")

    with (
        patch.object(wifi_scanner, "scan_networks", return_value=[legitimate]),
        patch.object(wifi_scanner, "current_connection", return_value=legitimate),
        patch.object(common, "log_event") as logger,
        patch.object(
            twin_detector.time, "sleep", side_effect=KeyboardInterrupt
        ) as sleep_mock,
    ):
        try:
            twin_detector.watch()
        except KeyboardInterrupt:
            pass

        assert logger.call_count == 0
        sleep_mock.assert_called_once_with(5)

        print("PASS")

    print("\nTOATE CELE 4 TESTE WATCH AU TRECUT!")
