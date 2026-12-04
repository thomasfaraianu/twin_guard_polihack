"""Punctul de pornire (Omul 4, branch feature/core).

Schelet: porneste fiecare bucla pe thread-ul ei. Un modul neterminat sau care
crapa afiseaza un mesaj, iar restul continua.
"""

import importlib
import threading
import time

LOOPS = [
    ("twin_detector", "watch"),
    ("dns_check", "watch"),
    ("cert_check", "watch"),
    ("responder", "respond"),
]


def run_loop(module_name, function_name):
    try:
        module = importlib.import_module(module_name)
        getattr(module, function_name)()
    except NotImplementedError:
        print(f"[{module_name}] inca neimplementat")
    except Exception as error:
        print(f"[{module_name}] eroare: {error!r}")


def main():
    threads = [threading.Thread(target=run_loop, args=loop, daemon=True) for loop in LOOPS]
    for thread in threads:
        thread.start()
    print("TwinGuard a pornit. Oprire cu Ctrl+C.")
    try:
        while any(thread.is_alive() for thread in threads):
            time.sleep(1)
    except KeyboardInterrupt:
        print("Oprit.")


if __name__ == "__main__":
    main()
