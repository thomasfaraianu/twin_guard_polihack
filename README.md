# TwinGuard

Aplicatie Windows in Python care recunoaste o copie falsa a unei retele Wi-Fi
(atacul Evil Twin) si deconecteaza laptopul inainte ca atacatorul sa-i poata
folosi traficul.

Rolurile complete si prompturile pentru AI: [docs/roluri_si_prompturi.pdf](docs/roluri_si_prompturi.pdf)

## Cine ce are

| Om | Branch | Fisiere |
|----|--------|---------|
| 1 | `feature/scanner` | `src/wifi_scanner.py`, `src/dns_check.py` |
| 2 | `feature/detector` | `src/fingerprint.py`, `src/twin_detector.py`, `tests/run_scenarios.py`, `docs/tabel_scenarii.md` |
| 3 | `feature/checks` | `src/cert_check.py`, `src/simulator.py` |
| 4 | `feature/core` | `src/common.py`, `src/risk_engine.py`, `src/responder.py`, `src/main.py` |
| 5 | `feature/ui` | `src/dashboard.py`, `docs/slideuri.md`, `docs/script_demo.md` |

## Instalare (o singura data)

```powershell
git clone https://github.com/thomasfaraianu/twin_guard_polihack.git
cd twin_guard_polihack
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
git switch feature/branch-ul-meu
```

## Pornire

```powershell
python src/main.py
streamlit run src/dashboard.py
```

Importurile intre module sunt directe, fara `src.`: `from common import log_event`.

## Contractul comun

Modulele scriu evenimente in `data/events.jsonl`, cate un JSON pe linie, prin
`log_event(source, type, message, ssid=None, bssid=None)` din `src/common.py`:

```json
{"time": "2026-12-04T21:30:05", "source": "wifi", "type": "wifi_open_clone", "message": "Polihack-Echipa apare si fara parola", "ssid": "Polihack-Echipa", "bssid": "aa:bb:cc:11:22:33"}
```

`source` este `wifi`, `dns`, `cert` sau `system` (pentru nucleu).

| type | Cine il scrie | Puncte | Deconecteaza? |
|------|---------------|--------|---------------|
| `wifi_duplicate` | Omul 2 | 20 | Nu, doar avertizeaza |
| `wifi_lookalike` | Omul 2 | 20 | Nu, doar avertizeaza |
| `wifi_open_clone` | Omul 2 | 40 | Nu, doar avertizeaza |
| `wifi_fingerprint_mismatch` | Omul 2 | 60 | Da |
| `dns_mismatch` | Omul 1 | 50 | Da |
| `cert_mismatch` | Omul 3 | 80 | Da |
| `auto_disconnect` | Omul 4 | 0 | Este chiar reactia |

Scor: suma punctelor tipurilor din ultimele 30 de secunde, fiecare tip o data, maximum 100.
Sub 30 verde, 30-59 galben, de la 60 rosu.

Fisierele de configurare stau in `data/`: `known_wifi.json`, `known_certs.json`,
`settings.json`.

## Lucrul cu git

Fiecare lucreaza pe branch-ul lui si nu atinge fisierele altuia.

```powershell
git add src/fisierul_meu.py
git commit -m "Ce am facut"
git push
```

Apoi deschizi un Pull Request catre `main`, iar omul 4 il uneste.
Ca sa iei munca celorlalti:

```powershell
git switch main
git pull
git switch feature/branch-ul-meu
git merge main
```

Nu urcati niciodata folderul `data/`. La conflicte, chemati omul 4.

## Testele din prima seara

- [ ] Omul 1: `netsh wlan show networks mode=bssid` arata BSSID-urile
- [ ] Omul 3: un script Python ia certificatul de la google.com si ii calculeaza amprenta
- [ ] Omul 1: un script primeste raspuns de la cloudflare-dns.com prin DoH
- [ ] Omul 4: `common.py` este pe `main`
- [ ] Doi oameni: doua telefoane fac hotspot cu acelasi nume, iar laptopul le vede pe amandoua

## Termene

| Cand | Ce trebuie sa mearga |
|------|----------------------|
| Vineri 22:00 | Testele de mai sus trec, scheletul porneste |
| Sambata 14:00 | Fiecare modul merge singur |
| Sambata 22:00 | Demo cap-coada cu telefoanele, inregistrat ca rezerva |
| Duminica 09:00 | Gata cu functii noi, doar reparatii si tabelul de scenarii |
| Duminica 14:00 | Doua repetitii de prezentare |

Integrati la fiecare sase ore.
