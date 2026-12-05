"""Ce site-uri verifica DNS-ul: o lista de site-uri populare plus, doar cu acordul
utilizatorului, site-urile lui cele mai vizitate.

Confidentialitate: din istoricul browserului pastram DOAR numele domeniului si numarul
de vizite (de exemplu "github.com": 43), local, in data/personal_domains.json.
Nu pastram adrese complete, cautari sau parole si nu trimitem istoricul nicaieri.
Singurul lucru care pleaca din laptop este intrebarea DNS criptata (DoH) pentru
fiecare domeniu verificat, exact ca atunci cand deschizi site-ul.
"""

import ipaddress
import json
import os
import shutil
import sqlite3
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

from common import DATA_DIR, DEFAULT_HOSTS

PERSONAL_FILE = DATA_DIR / "personal_domains.json"

# Site-uri des folosite, verificate pe o retea reala: raspund la DNS si au un
# certificat pe care Python il poate valida (ing.ro a fost scos: lanț incomplet).
POPULAR_DOMAINS = [
    "google.com", "youtube.com", "gmail.com", "facebook.com", "instagram.com",
    "whatsapp.com", "tiktok.com", "x.com", "reddit.com", "linkedin.com",
    "wikipedia.org", "github.com", "microsoft.com", "outlook.com", "office.com",
    "apple.com", "amazon.com", "netflix.com", "spotify.com", "twitch.tv",
    "discord.com", "zoom.us", "chatgpt.com", "openai.com", "cloudflare.com",
    "yahoo.com", "paypal.com", "revolut.com", "steampowered.com",
    "emag.ro", "olx.ro", "bancatransilvania.ro", "bcr.ro", "brd.ro",
    "digi24.ro", "utcluj.ro",
]

PERSONAL_LIMIT = 20  # cele mai vizitate domenii din istoric
HISTORY_ROWS = 2000  # cate adrese citim din istoric, in ordinea vizitelor
REFRESH_SECONDS = 600  # recitim istoricul cel mult o data la 10 minute

_last_refresh = 0.0


def extract_domain(url):
    """Numele site-ului dintr-o adresa: 'https://www.GitHub.com/x?y' -> 'github.com'.

    Intoarce None pentru adrese care nu sunt site-uri publice (fisiere, localhost, IP-uri).
    """
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https"):
        return None
    host = (parts.hostname or "").lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    if not host or "." not in host or host.endswith((".local", ".localhost", ".internal")):
        return None
    try:
        ipaddress.ip_address(host)
        return None  # adresa IP, nu nume de site
    except ValueError:
        return host


def history_files():
    """Fisierele de istoric ale browserelor instalate (Chrome, Edge, Brave, Firefox)."""
    local = Path(os.environ.get("LOCALAPPDATA", ""))
    roaming = Path(os.environ.get("APPDATA", ""))
    files = []
    for browser in (
        local / "Google" / "Chrome" / "User Data",
        local / "Microsoft" / "Edge" / "User Data",
        local / "BraveSoftware" / "Brave-Browser" / "User Data",
    ):
        for profile in ("Default", "Profile 1", "Profile 2", "Profile 3"):
            path = browser / profile / "History"
            if path.is_file():
                files.append(("chromium", path))
    firefox = roaming / "Mozilla" / "Firefox" / "Profiles"
    if firefox.is_dir():
        for path in firefox.glob("*/places.sqlite"):
            files.append(("firefox", path))
    return files


def read_history_counts(files=None):
    """Numarul de vizite pe domeniu, din istoricul local. Nu pastreaza adresele."""
    counts = {}
    queries = {
        "chromium": "SELECT url, visit_count FROM urls ORDER BY visit_count DESC LIMIT ?",
        "firefox": "SELECT url, visit_count FROM moz_places ORDER BY visit_count DESC LIMIT ?",
    }
    for kind, path in files if files is not None else history_files():
        # browserul tine fisierul deschis: lucram pe o copie temporara, apoi o stergem
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "history.sqlite"
            try:
                shutil.copy2(path, copy)
                connection = sqlite3.connect(f"file:{copy}?mode=ro", uri=True)
                try:
                    rows = connection.execute(queries[kind], (HISTORY_ROWS,)).fetchall()
                finally:
                    connection.close()
            except (OSError, sqlite3.Error):
                continue  # browser care nu poate fi citit: il sarim
        for url, visits in rows:
            domain = extract_domain(url or "")
            if domain:
                counts[domain] = counts.get(domain, 0) + int(visits or 0)
    return counts


def get_frequent_domains(counts, limit=PERSONAL_LIMIT):
    """Cele mai vizitate domenii, cu numarul de vizite."""
    top = sorted(counts.items(), key=lambda item: item[1], reverse=True)[:limit]
    return dict(top)


def load_personal_domains():
    try:
        with open(PERSONAL_FILE, encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_personal_domains(domains):
    DATA_DIR.mkdir(exist_ok=True)
    with open(PERSONAL_FILE, "w", encoding="utf-8") as file:
        json.dump(domains, file, indent=2, ensure_ascii=False)


def forget_personal_domains():
    """Sterge profilul local (butonul din dashboard)."""
    PERSONAL_FILE.unlink(missing_ok=True)


def refresh_personal_domains(force=False):
    """Recalculeaza domeniile frecvente din istoric, cel mult o data la 10 minute."""
    global _last_refresh
    if not force and time.monotonic() - _last_refresh < REFRESH_SECONDS:
        return load_personal_domains()
    _last_refresh = time.monotonic()
    domains = get_frequent_domains(read_history_counts())
    save_personal_domains(domains)
    return domains


def select_domains(settings):
    """Lista finala pentru verificarea DNS: setari + populare + personale (cu acord)."""
    chosen = list(settings.get("dns_domains") or DEFAULT_HOSTS)
    chosen += POPULAR_DOMAINS
    if settings.get("use_history"):
        chosen += list(refresh_personal_domains())
    unique = []
    for domain in chosen:
        if domain and domain not in unique:
            unique.append(domain)
    return unique
