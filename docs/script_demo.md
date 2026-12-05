# Script de demo (Omul 5)

Folosim doar echipamentele noastre: doua telefoane si un laptop. Nu atingem reteaua
salii si nu captam traficul nimanui.

Pregatire: telefonul A face hotspot `Polihack-Echipa` cu parola WPA2. Telefonul B
ramane pregatit cu acelasi nume, dar fara parola.

| Pas | Ce facem | Ce se vede | Cine vorbeste |
|-----|----------|------------|---------------|
| 1 | Laptopul se conecteaza la A; "Invata reteaua curenta", apoi invatam certificatele | Scor verde | |
| 2 | Pornim hotspotul B | Comparatia "cunoscuta, WPA2" / "clona, fara parola"; scor galben | |
| 3 | Oprim A si conectam laptopul la B | Alerta, deconectare automata; scor rosu | |
| 4 | [SIMULARE] Pornim serverul cu certificat fals | Verificarea il respinge | |
| 5 | Aratam jurnalul | Toate evenimentele, cu ore | |

## Plan de rezerva

Daca hotspoturile nu merg: butonul "Simuleaza certificat fals" si `demo/fake_scan.json`.
Inregistram demo-ul real de sambata seara.

## Limitele (le spunem noi)

- Un atacator poate copia si adresa routerului, de aceea exista verificarile DNS si de certificate.
- In cladirile mari, aceeasi retea are multe routere: alarme false pana le invatam pe toate.
- Retelele cu pagina de autentificare pot semana cu un atac pana ne autentificam.
- Aplicatia nu inlocuieste VPN-ul si HTTPS-ul.
