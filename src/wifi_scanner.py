network = {
    "ssid": "Polihack-WiFi",
    "bssid": "aa:bb:cc:11:22:33",
    "auth": "WPA2-Personal",
    "encryption": "CCMP",
    "signal": 85,
    "channel": 6,
}
import subprocess
import locale
import re
import ctypes


def run_command(command):
    encoding = f"cp{ctypes.windll.kernel32.GetOEMCP()}"  # construieste un string"""
    # ctypes permite apelarea functiilor sistemului de operare
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding=encoding,
        errors="replace",
        timeout=15,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stdout + result, stderr)

    return result.stdout


def scan_networks():
    """Lista retelelor din jur, cate un dictionar pentru fiecare BSSID."""
    output = run_command(["netsh", "wlan", "show", "mode=bssid"])
    networks=[]
    ssid = ""
    auth = ""
    encryption = ""
     #initializam punctul de acces din lista returnata de Windows
    current = None

    for line in output.splitlines():
        line=line.strip()
        if ":" not in line:
            continue

        key,value = line.split(":",1)
        key= key.strip().lower()
        value= value.strip()

        if(re.fullmatch(r"ssid\s+\d+",key)):#daca e de forma ssid 1#
            ssid=value
            auth=""
            encryption=""
            current = None


    
    

    raise NotImplementedError


def current_connection():
    """Reteaua la care sunt conectat acum (aceleasi chei) sau None."""
    raise NotImplementedError


def load_fake_scan(path):
    """Aceeasi lista, citita dintr-un fisier JSON (demo fara Wi-Fi)."""
    raise NotImplementedError
