# TwinGuard

Aplicație Windows, scrisă în Python, care recunoaște o copie falsă a unei rețele Wi-Fi (atacul **Evil Twin**) și deconectează automat laptopul înainte ca atacatorul să-i poată folosi traficul.

Proiect realizat la **Polihack 2026**, categoria Cybersecurity.

## Ce face

TwinGuard rulează în fundal și combină patru verificări cu o reacție automată:

| Verificare | Ce prinde |
|---|---|
| **Rețelele din jur** | o rețea cu același nume ca una învățată, dar fără parolă sau cu alt router (BSSID); nume făcute să semene („Ianis’s iPhone” / „Ianiss-iPhone”) |
| **Amprenta rețelei curente** | conectarea la o rețea cu același nume, dar alt router, altă autentificare sau altă criptare decât cele învățate |
| **DNS** | compară răspunsul DNS al rețelei cu DNS over HTTPS (Cloudflare, apoi Google) pentru 36 de site-uri populare și site-urile vizitate des; adresele diferite sunt confirmate prin certificat înainte de alarmă |
| **Certificate TLS** | un site care prezintă un certificat invalid (semn că cineva se dă drept el) |
| **Reacția** | un scor de risc de la 0 la 100 și deconectare automată (`netsh wlan disconnect`) la o dovadă gravă |

## Cum funcționează

```
wifi_scanner ─┐
twin_detector ┤                                    ┌─► risk_engine ─► dashboard (scor, alerte)
dns_check ────┼─► log_event() ─► data/events.jsonl ┤
cert_check ───┘                                    └─► responder ─► netsh wlan disconnect
```

Modulele nu se apelează între ele: fiecare scrie ce observă într-un jurnal comun (`data/events.jsonl`), iar scorul, deconectarea și interfața citesc din jurnal. `main.py` pornește cele patru bucle pe fire separate și repornește automat, după 10 secunde, orice modul care se oprește cu o eroare.

### Evenimente și scor

| Tip | Sursă | Puncte | Deconectează? |
|---|---|---|---|
| `wifi_duplicate` | rețea cu nume învățat, dar BSSID necunoscut, în jur | 20 | nu |
| `wifi_lookalike` | nume aproape identic cu o rețea învățată | 20 | nu |
| `wifi_open_clone` | rețea învățată care apare și fără parolă | 40 | nu |
| `wifi_fingerprint_mismatch` | rețeaua curentă nu corespunde amprentei | 60 | **da** |
| `dns_mismatch` | rețeaua dă răspunsuri DNS false | 50 | **da** |
| `cert_mismatch` | certificat invalid pentru un site verificat | 80 | **da** |
| `auto_disconnect` | TwinGuard a deconectat laptopul | 0 | (este reacția) |

- **Scorul** = suma punctelor pentru tipurile apărute în ultimele **30 de secunde**, fiecare tip numărat o singură dată, maximum 100. Sub 30 verde, 30–59 galben, de la 60 roșu.
- **Deconectarea** are loc doar pentru evenimentele grave, doar dacă privesc rețeaua la care ești conectat, doar cu protecția pornită și cel mult o dată la 30 de secunde.
- **Verificarea DNS** dă alarmă dacă rețeaua răspunde cu o adresă nepublică pentru un site public, dacă dă o adresă unui domeniu care nu există (inclusiv domeniul de control `twinguard-test.invalid`), sau dacă trimite către un server cu certificat fals, în timp ce serverul real are certificat valid.

## Cerințe

- **Windows 10 sau 11**, cu adaptor Wi-Fi (scanarea folosește `netsh` și funcția Windows `WlanScan`).
- **Locația pornită** în Windows (Setări → Confidențialitate și securitate → Locație); fără ea, Windows nu arată rețelele din jur.
- **Python 3** (proiectul a fost testat cu Python 3.15).
- Conexiune la internet pentru verificările DNS și de certificate.

## Instalare

```powershell
git clone https://github.com/thomasfaraianu/twin_guard_polihack.git
cd twin_guard_polihack
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Pornire

Sunt două programe separate; pornește-le în două terminale deschise în folderul proiectului.

**1. Motorul de protecție** (cele patru bucle):

```powershell
.venv\Scripts\python.exe src/main.py
```

La pornire afișează dacă protecția automată e pornită și dacă deconectarea e reală sau doar simulată.

**2. Dashboardul:**

```powershell
.venv\Scripts\python.exe -m streamlit run src/dashboard.py --server.address 127.0.0.1
```

Se deschide în browser la `http://127.0.0.1:8501`. Opțiunea `--server.address 127.0.0.1` face ca dashboardul să fie accesibil doar de pe laptop, nu și din rețeaua Wi-Fi.

Nu e nevoie să activezi mediul virtual: comenzile folosesc direct Python-ul din `.venv`. Dacă preferi activarea (`.venv\Scripts\Activate.ps1`) și PowerShell o blochează, rulează întâi `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`.

Oprire: `Ctrl+C` în fiecare terminal.

### Primii pași

1. Conectează-te la rețeaua ta de încredere și apasă **Învață rețeaua curentă** în dashboard.
2. Lasă motorul să ruleze: scorul rămâne 0 cât timp rețeaua corespunde amprentei.
3. Pentru o demonstrație sigură, apasă **Simulează certificat fals** (vezi mai jos).

## Dashboardul

- **Starea conexiunii**: scorul de risc, rețeaua curentă (nume, parolă, semnal, BSSID) și dacă e de încredere, necunoscută sau suspectă.
- **Rețeaua reală și clona ei**: comparația dintre rețeaua învățată și o copie apărută în jur.
- **Istoricul alertelor**: alertele repetate sunt grupate în incidente, cu durată și stare.
- În bara laterală:
  - **Învață rețeaua curentă**: salvează amprenta rețelei în `data/known_wifi.json`;
  - **Protecție automată**: pornește sau oprește deconectarea automată;
  - **Mod demonstrativ**: deconectarea doar se simulează (apare „[SIMULARE]” în jurnal);
  - **Simulează certificat fals / Oprește atacul**: atacul demonstrativ;
  - **Resetează istoricul**: golește jurnalul de alerte (`data/events.jsonl`);
  - **Ce înseamnă punctele**: tabelul de puncte.

## Demonstrația cu certificat fals

Butonul **Simulează certificat fals** pornește, doar pe laptop, un server HTTPS la `127.0.0.1:8443`, cu un certificat autosemnat, și îl adaugă temporar la site-urile verificate. Verificarea certificatelor îl detectează (`cert_mismatch`, 80 de puncte), iar responderul deconectează laptopul de la Wi-Fi (sau doar simulează, în modul demonstrativ). Atacul se oprește singur la 5 secunde după detectare sau după cel mult 45 de secunde.

Clona Wi-Fi se demonstrează fizic, cu un al doilea telefon care pornește un hotspot cu același nume ca rețeaua învățată, dar fără parolă.

## Structura proiectului

| Fișier | Rol |
|---|---|
| `src/main.py` | punctul de pornire: pornește și supraveghează buclele |
| `src/common.py` | jurnalul de evenimente (`log_event`, `read_events`) și setările |
| `src/wifi_scanner.py` | rețelele din jur și conexiunea curentă (`netsh`, `WlanScan`); înțelege Windows în engleză și română |
| `src/fingerprint.py` | amprentele rețelelor de încredere (`data/known_wifi.json`) |
| `src/twin_detector.py` | detectarea clonelor și verificarea amprentei, la 5 secunde |
| `src/dns_check.py` | verificarea DNS, la 10 secunde, 10 domenii în paralel |
| `src/domains.py` | lista de domenii pentru DNS: populare + frecvente din istoric |
| `src/cert_check.py` | verificarea certificatelor, la 10 secunde |
| `src/simulator.py` | serverul local cu certificat fals, pentru demonstrație |
| `src/risk_engine.py` | scorul de risc, nivelul și evenimentele grave |
| `src/responder.py` | deconectarea automată, verificată la 3 secunde |
| `src/dashboard.py` | interfața Streamlit |
| `tests/` | teste, scrise ca scripturi Python |
| `demo/fake_scan.json` | o scanare de exemplu (rețea reală + clonă fără parolă) |
| `.streamlit/config.toml` | tema interfeței |

## Setări și date locale

Toate datele stau local, în folderul `data/` (creat la prima rulare, nu se urcă pe GitHub):

| Fișier | Conține |
|---|---|
| `events.jsonl` | jurnalul de evenimente, un JSON pe linie |
| `settings.json` | setările (vezi mai jos); ce lipsește primește valoarea implicită |
| `known_wifi.json` | rețelele învățate |
| `known_certs.json` | amprentele certificatelor valide văzute |
| `personal_domains.json` | site-urile frecvente din istoricul browserului: doar domeniul și numărul de vizite |
| `fake_cert.pem`, `fake_key.pem` | certificatul simulatorului |

| Setare | Implicit | Efect |
|---|---|---|
| `protection_on` | `true` | deconectarea automată |
| `demo_mode` | `false` | `true` = deconectarea doar se simulează |
| `cert_hosts` | 5 site-uri | site-urile pentru verificarea certificatelor |
| `dns_domains` | 5 site-uri | site-urile de bază pentru DNS (pe lângă cele 36 populare) |
| `use_history` | `true` | adaugă la verificarea DNS cele mai vizitate 20 de domenii din istoricul Chrome, Edge, Brave sau Firefox |

**Confidențialitate.** Din istoricul browserului se păstrează doar numele domeniului și numărul de vizite, local; istoricul se citește dintr-o copie temporară, fără să fie modificat, cel mult o dată la 10 minute, și nu se trimite nicăieri. Singurul lucru care pleacă din laptop este întrebarea DNS criptată pentru fiecare domeniu verificat. Pentru a opri funcția, pune `"use_history": false` în `data/settings.json` și șterge `data/personal_domains.json`.

## Teste

Testele sunt scripturi Python obișnuite, nu teste `pytest`. Rulează-le din folderul proiectului:

```powershell
.venv\Scripts\python.exe tests\test_risk.py
.venv\Scripts\python.exe tests\test_responder.py
.venv\Scripts\python.exe tests\test_main.py
.venv\Scripts\python.exe tests\test_domains.py
.venv\Scripts\python.exe tests\test_dns_check.py
.venv\Scripts\python.exe tests\test_watch.py
.venv\Scripts\python.exe tests\test_detector_integration.py
.venv\Scripts\python.exe src\fingerprint.py
.venv\Scripts\python.exe src\twin_detector.py
```

| Test | Verifică |
|---|---|
| `test_risk.py` | scorul, nivelul și evenimentele grave, pe evenimente inventate |
| `test_responder.py` | când deconectează și când nu (pauză, altă rețea, protecție oprită), fără să ruleze `netsh` |
| `test_main.py` | pornirea modulelor și repornirea celor care se opresc cu eroare |
| `test_domains.py` | lista de domenii și citirea istoricului, pe istorice inventate (22 de verificări) |
| `test_dns_check.py` | regulile DNS pe răspunsuri simulate |
| `test_watch.py`, `test_detector_integration.py` | bucla detectorului și evenimentele scrise, în foldere temporare |
| `src/fingerprint.py`, `src/twin_detector.py` | testele interne ale amprentei (6) și ale detectorului (13) |

Testele nu deconectează laptopul, nu citesc istoricul real și nu scriu în `data/`. `tests/run_scenarios.py` este pregătit pentru scenariile din `demo/scenarios/`, care nu sunt încă scrise.

## Limite cunoscute

- **Alarme false** în clădiri cu multe routere legitime încă neînvățate și la hotspoturile de telefon care își schimbă BSSID-ul: amprenta le vede ca routere necunoscute. Soluția de acum: învățarea rețelei din mai multe locuri.
- **Rețele cu pagină de login**: înainte de autentificare, rețeaua redirecționează site-urile, deci verificările DNS și de certificate pot da alarme false. Detectarea clonei și amprenta funcționează normal.
- **Atacatorul care doar ascultă** traficul, fără să-l modifice, cu o clonă perfectă (nume, router, parolă), nu poate fi detectat.
- **VPN și DNS filtrat**: un DNS care blochează domenii (răspuns `0.0.0.0`) sau un DNS intern de firmă pot fi semnalate ca manipulare.
- **Doar Windows** deocamdată.

## Direcții de dezvoltare

1. Aplicație mobilă, întâi pe Android.
2. Amprenta extinsă: detectarea atacurilor ARP și DHCP din rețeaua reală.
3. VPN pornit automat pe rețelele suspecte.
4. Protecție web pentru domeniile făcute să semene (`gooogle.com`).

## Echipa

| | Contribuție |
|---|---|
| Ismail Ania | scannerul Wi-Fi și verificarea DNS |
| Ielciu Teodora | amprenta rețelei și detectarea clonei |
| Ianis Chișu | certificatele și simulatorul de atac |
| Fărăianu Thomas | nucleul: jurnalul, scorul, deconectarea și pornirea |
| Râjnoveanu Matei | interfața |

## Utilizare responsabilă

TwinGuard este o aplicație defensivă: citește doar ce vede Windows despre rețelele din jur și își verifică propriile conexiuni. Simulatorul rulează exclusiv pe laptop (`127.0.0.1`). Testele cu rețele reale se fac doar pe echipamente proprii.
