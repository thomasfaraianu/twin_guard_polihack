"""Teste pentru noul strat DNS: lista de site-uri, istoricul (cu date inventate)
si detectarea unui site fals cu IP public. Nu citeste istoricul real si nu scrie
in data/."""

import sqlite3
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import dns_check
import domains

# Izolare de calculatorul real: profilul personal se scrie intr-un folder temporar,
# iar orice incercare de a citi istoricul real al browserelor opreste testul.
TEMP = Path(tempfile.mkdtemp())
domains.PERSONAL_FILE = TEMP / "personal_domains.json"


def real_history_forbidden():
    raise AssertionError("testele nu au voie sa citeasca istoricul real")


domains.history_files = real_history_forbidden

passed = 0


def check(name, condition):
    global passed
    assert condition, name
    passed += 1
    print("PASS", name)


# --- extract_domain ---
check("domeniu din adresa", domains.extract_domain("https://www.GitHub.com/a?b=1") == "github.com")
check("fisier local ignorat", domains.extract_domain("file:///C:/x.html") is None)
check("adresa IP ignorata", domains.extract_domain("http://192.168.1.1/admin") is None)
check("localhost ignorat", domains.extract_domain("http://localhost:8501") is None)

# --- istoric inventat (Chrome si Firefox) ---
with tempfile.TemporaryDirectory() as folder:
    chrome = Path(folder) / "History"
    db = sqlite3.connect(chrome)
    db.execute("CREATE TABLE urls (url TEXT, visit_count INTEGER)")
    db.executemany("INSERT INTO urls VALUES (?, ?)", [
        ("https://github.com/a", 30), ("https://www.github.com/b", 13),
        ("https://emag.ro/", 20), ("http://localhost:8501", 99), ("file:///x", 50),
    ])
    db.commit()
    db.close()
    firefox = Path(folder) / "places.sqlite"
    db = sqlite3.connect(firefox)
    db.execute("CREATE TABLE moz_places (url TEXT, visit_count INTEGER)")
    db.executemany("INSERT INTO moz_places VALUES (?, ?)", [("https://exemplu.ro/", 7)])
    db.commit()
    db.close()
    counts = domains.read_history_counts([("chromium", chrome), ("firefox", firefox)])
check("vizite adunate pe domeniu", counts == {"github.com": 43, "emag.ro": 20, "exemplu.ro": 7})
check("top domenii", list(domains.get_frequent_domains(counts, 2)) == ["github.com", "emag.ro"])

# --- profilul personal: doar domeniu si numar, in folderul temporar ---
with patch.object(domains, "read_history_counts", return_value=counts):
    saved = domains.refresh_personal_domains(force=True)
check("profil salvat doar cu domeniu si numar de vizite",
      domains.load_personal_domains() == {"github.com": 43, "emag.ro": 20, "exemplu.ro": 7})
check("profilul nu contine adrese complete",
      "/" not in domains.PERSONAL_FILE.read_text(encoding="utf-8"))
with patch.object(domains, "read_history_counts", side_effect=AssertionError("recitit prea des")):
    check("istoricul nu e recitit mai des de 10 minute",
          domains.refresh_personal_domains() == saved)
domains.forget_personal_domains()
check("stergerea profilului", not domains.PERSONAL_FILE.exists())

# --- select_domains ---
with patch.object(domains, "refresh_personal_domains", return_value={"exemplu.ro": 7}):
    fara = domains.select_domains({"dns_domains": ["google.com"], "use_history": False})
    cu = domains.select_domains({"dns_domains": ["google.com"], "use_history": True})
check("fara acord: fara site-uri personale", "exemplu.ro" not in fara)
check("cu acord: site-urile personale incluse", "exemplu.ro" in cu)
check("fara dubluri", len(fara) == len(set(fara)))
check("site-urile populare sunt incluse", "emag.ro" in fara and len(fara) >= 36)

# --- check_dns: domenii in paralel, fara retea ---
with patch.object(dns_check, "resolve_doh", return_value=({"142.250.1.1"}, False)), \
     patch.object(dns_check, "resolve_system", return_value={"142.250.1.1"}):
    check("toate domeniile verificate, nicio problema", dns_check.check_dns(fara) == [])
with patch.object(dns_check, "resolve_doh", side_effect=RuntimeError("fara internet")), \
     patch.object(dns_check, "resolve_system", return_value={"10.0.0.1"}):
    check("fara internet (DoH indisponibil): nicio alarma", dns_check.check_dns(fara) == [])

# --- detectarea site-ului fals cu IP public ---
REAL, FAKE = "142.250.1.1", "51.15.0.66"  # doua adrese publice obisnuite


def scenario(system_ips, doh_ips, certs):
    with patch.object(dns_check, "resolve_system", return_value=set(system_ips)), \
         patch.object(dns_check, "resolve_doh", return_value=(set(doh_ips), False)), \
         patch.object(dns_check, "cert_at_ip", side_effect=lambda d, ip: certs[ip]):
        return dns_check.check_domain("emag.ro")


check("IP public al hackerului, certificat fals -> alerta",
      len(scenario([FAKE], [REAL], {FAKE: False, REAL: True})) == 1)
check("alt server al aceluiasi site (certificat valid) -> nimic",
      scenario([FAKE], [REAL], {FAKE: True, REAL: True}) == [])
check("site configurat gresit si la serverul real -> nimic (fara alarma falsa)",
      scenario([FAKE], [REAL], {FAKE: False, REAL: False}) == [])
check("serverul nu raspunde -> nimic",
      scenario([FAKE], [REAL], {FAKE: None, REAL: True}) == [])
check("aceleasi adrese ca DoH -> nimic, fara verificare de certificat",
      scenario([REAL], [REAL], {}) == [])
check("adresa privata -> alerta, ca inainte",
      len(scenario(["192.168.1.50"], [REAL], {})) == 1)

print(f"\nTOATE CELE {passed} TESTE AU TRECUT!")
