# Tabelul de scenarii (Omul 2)

| Scenariu | Ce ar trebui sa se intample | Ce a dat aplicatia | Alarma falsa? |
|----------|-----------------------------|--------------------|---------------|
| Reteaua cunoscuta, singura in zona | Nimic, scor verde | | |
| Clona fara parola langa reteaua cunoscuta | `wifi_open_clone` | | |
| Clona cu aceeasi securitate si BSSID necunoscut | `wifi_duplicate` | | |
| Conectat la clona | `wifi_fingerprint_mismatch` si deconectare | | |
| Router legitim in plus, invatat | Nimic | | |
| Router legitim in plus, neinvatat | `wifi_duplicate`, alarma falsa asteptata | | |
| Retea necunoscuta, fara pereche | Nimic, eticheta "necunoscuta" | | |
| Certificat fals din simulator | `cert_mismatch` | | |
