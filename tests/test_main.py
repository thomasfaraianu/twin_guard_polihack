import sys
import threading
import time
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import main

# module false, ca sa nu pornim scanarea sau deconectarea reala
calls = {"n": 0}


def crashes_twice():
    calls["n"] += 1
    if calls["n"] <= 2:
        raise RuntimeError("Locatia este oprita")
    while True:
        time.sleep(1)


def not_ready():
    raise NotImplementedError


def runs_forever():
    while True:
        time.sleep(1)


fakes = {"fals_detector": crashes_twice, "fals_dns": not_ready, "fals_responder": runs_forever}
for name, function in fakes.items():
    module = types.ModuleType(name)
    module.go = function
    sys.modules[name] = module

main.LOOPS = [(name, "go") for name in fakes] + [("modul_inexistent", "go")]
main.RESTART_SECONDS = 0.2
main.load_settings = lambda: {"protection_on": True, "demo_mode": True}

threading.Thread(target=main.main, daemon=True).start()
time.sleep(1.5)
print("\nfals_detector a pornit de", calls["n"], "ori (asteptat: 3)")
