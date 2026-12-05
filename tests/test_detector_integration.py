import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json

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
    data_dir = Path(temp_dir)

    with (
        patch.object(fingerprint, "KNOWN_FILE", data_dir / "known_wifi.json"),
        patch.object(common, "DATA_DIR", data_dir),
        patch.object(common, "EVENTS_FILE", data_dir / "events.jsonl"),
        patch.object(wifi_scanner, "scan_networks", return_value=[clone]),
        patch.object(wifi_scanner, "current_connection", return_value=clone),
        patch.object(twin_detector.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        # Memoram reteaua legitima
        fingerprint.learn(legitimate)

        # Pornim monitorizarea pentru o singura iteratie
        try:
            twin_detector.watch()
        except KeyboardInterrupt:
            pass

        # TEST 1 - Crearea fisierului de evenimente
        print("\nTEST 1 - Crearea jurnalului")
        assert common.EVENTS_FILE.exists()
        print("PASS")

        # TEST 2 - Citirea evenimentelor reale
        print("\nTEST 2 - Citirea evenimentelor")
        events = common.read_events()
        assert len(events) == 2
        print(json.dumps(events, indent=4))
        print("PASS")

        # TEST 3 - Verificarea tipurilor de alerta
        print("\nTEST 3 - Tipurile alertelor")
        types = {event["type"] for event in events}

        assert types == {
            "wifi_open_clone",
            "wifi_fingerprint_mismatch",
        }
        print("PASS")

        # TEST 4 - Verificarea structurii evenimentelor
        print("\nTEST 4 - Structura evenimentelor")

        for event in events:
            assert event["source"] == "wifi"
            assert event["ssid"] == clone["ssid"]
            assert event["bssid"] == clone["bssid"]
            assert event["message"]
            assert event["time"]

        print("PASS")

        print("\nTOATE CELE 4 TESTE DE INTEGRARE AU TRECUT!")
