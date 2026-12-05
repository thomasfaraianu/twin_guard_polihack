"""Punctul de pornire (Omul 4, branch feature/core).

Porneste fiecare bucla pe thread-ul ei. Un modul neterminat e sarit, iar unul
care da eroare e repornit dupa RESTART_SECONDS. Pornire: python src/main.py
"""

import importlib
import threading
import time

from common import load_settings

RESTART_SECONDS = 10

LOOPS = [
    ("twin_detector", "watch"),
    ("dns_check", "watch"),
    ("cert_check", "watch"),
    ("responder", "respond"),
]


def run_loop(module_name, function_name):
    """Ruleaza o bucla; daca se opreste din cauza unei erori, o reporneste."""
    while True:
        try:
            module = importlib.import_module(module_name)
            print(f"[pornit] {module_name}")
            getattr(module, function_name)()
            print(f"[{module_name}] s-a oprit singur")
        except NotImplementedError:
            print(f"[lipsa] {module_name}: inca neimplementat")
            return
        except ImportError as error:
            print(f"[lipsa] {module_name}: nu se poate importa ({error})")
            return
        except Exception as error:
            print(
                f"[{module_name}] eroare: {error!r}; repornesc in {RESTART_SECONDS} s"
            )
        time.sleep(RESTART_SECONDS)


def print_header():
    settings = load_settings()
    print("TwinGuard pornit")
    if settings["protection_on"]:
        print(" Protectie automata: PORNITA")
    else:
        print(" Protectie automata: OPRITA")
    if settings["demo_mode"]:
        print(" Mod demonstrativ: PORNIT (deconectarea doar se simuleaza)")
    else:
        print(" Mod demonstrativ: OPRIT (deconectarea e REALA)")
    print("Oprire cu Ctrl+C.\n")


def main():
    print_header()
    threads = []
    for module_name, function_name in LOOPS:
        thread = threading.Thread(
            target=run_loop,
            args=(module_name, function_name),
            name=module_name,
            daemon=True,
        )
        thread.start()
        threads.append(thread)
    try:
        while any(thread.is_alive() for thread in threads):
            time.sleep(1)
        print("Niciun modul nu ruleaza. TwinGuard se opreste.")
    except KeyboardInterrupt:
        print("\nTwinGuard oprit.")


if __name__ == "__main__":
    main()
