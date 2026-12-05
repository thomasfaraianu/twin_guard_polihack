"""Dashboardul TwinGuard (Omul 5, branch feature/ui).

Pornire: streamlit run src/dashboard.py

Cum functioneaza Streamlit: la fiecare click, tot fisierul ruleaza din nou de sus
pana jos. Ce trebuie tinut minte intre rulari se pune in st.session_state.
"""

import sys
import math
from datetime import datetime
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import load_settings, log_event, read_events, save_settings
from risk_engine import POINTS, SEVERE, current_threats, risk_level, risk_score

st.set_page_config(page_title="TwinGuard", page_icon="🛡️", layout="wide")

def render_hero(scor: int, nivel: str, protection_on: bool):
    # Culorile gradientului se adaptează automat la nivelul de risc
    teme = {
        "verde": ("#10b981", "#3b82f6", "#22c55e", "SISTEM SIGUR"),
        "galben": ("#f59e0b", "#ea580c", "#f59e0b", "ATENȚIE — RISC MODERAT"),
        "rosu": ("#ef4444", "#db2777", "#ef4444", "ALERTĂ — POSIBIL EVIL TWIN"),
    }
    grad_from, grad_to, accent, eticheta = teme.get(
        nivel, ("#6366f1", "#a855f7", "#a1a1aa", nivel.upper())
    )
    status_pill = (
        "🟢 Protecție automată PORNITĂ"
        if protection_on
        else "⚪ Protecție automată OPRITĂ"
    )

    st.markdown(
        f"""
        <style>
            /* Stilizare generală în stil 21st.dev / shadcn */
            .tg-hero {{
                position: relative;
                overflow: hidden;
                border-radius: 20px;
                border: 1px solid rgba(255, 255, 255, 0.1);
                background: rgba(24, 24, 27, 0.65);
                padding: 48px 24px 40px 24px;
                text-align: center;
                margin-bottom: 24px;
            }}
            .tg-blob {{
                position: absolute;
                inset: -40% -10% auto -10%;
                height: 360px;
                background: linear-gradient(135deg, {grad_from}, {grad_to});
                clip-path: polygon(
                    74.1% 44.1%, 100% 61.6%, 97.5% 26.9%, 85.5% 0.1%,
                    80.7% 2%, 72.5% 32.5%, 60.2% 62.4%, 52.4% 68.1%,
                    47.5% 58.3%, 45.2% 34.5%, 27.5% 76.7%, 0.1% 64.9%,
                    17.9% 100%, 27.6% 76.8%, 76.1% 97.7%, 74.1% 44.1%
                );
                filter: blur(70px);
                opacity: 0.35;
                z-index: 0;
                pointer-events: none;
            }}
            .tg-content {{
                position: relative;
                z-index: 1;
                max-width: 720px;
                margin: 0 auto;
            }}
            .tg-pill {{
                display: inline-block;
                padding: 6px 14px;
                border-radius: 9999px;
                font-size: 13px;
                font-weight: 500;
                color: #e4e4e7;
                background: rgba(255, 255, 255, 0.06);
                border: 1px solid rgba(255, 255, 255, 0.14);
                margin-bottom: 18px;
            }}
            .tg-hero-title {{
                font-size: 52px;
                font-weight: 700;
                letter-spacing: -0.03em;
                color: #fafafa;
                margin: 0;
                line-height: 1.1;
            }}
            .tg-desc {{
                font-size: 16px;
                color: #a1a1aa;
                margin: 14px auto 26px auto;
                max-width: 560px;
            }}
            .tg-score-box {{
                display: inline-flex;
                align-items: center;
                gap: 16px;
                padding: 12px 24px;
                border-radius: 14px;
                background: rgba(9, 9, 11, 0.75);
                border: 1px solid {accent};
                box-shadow: 0 0 28px -6px {accent};
            }}
            .tg-score-num {{
                font-size: 32px;
                font-weight: 700;
                color: {accent};
            }}
            .tg-score-label {{
                text-align: left;
                font-size: 13px;
                color: #d4d4d8;
                line-height: 1.3;
            }}
            /* Carduri mai curate pentru metricele Streamlit de dedesubt */
            div[data-testid="stMetric"] {{
                background: rgba(24, 24, 27, 0.7);
                border: 1px solid rgba(255, 255, 255, 0.08);
                padding: 14px 18px;
                border-radius: 12px;
            }}
        </style>

        <div class="tg-hero tg-beam" style="--beam-c1: {grad_from}; --beam-c2: {grad_to};">
            <div class="tg-blob"></div>
            <div class="tg-content">
                <div class="tg-pill">{status_pill} &nbsp;•&nbsp; Evil Twin Wi-Fi Defense</div>
                <h1 class="tg-hero-title">TwinGuard</h1>
                <p class="tg-desc">
                    Detectare în timp real a rețelelor Wi-Fi false, verificarea amprentei routerului
                    și deconectare automată înainte ca traficul tău să fie interceptat.
                </p>
                <div class="tg-score-box">
                    <div class="tg-score-num">{scor}<span style="font-size:16px; color:#71717a;">/100</span></div>
                    <div class="tg-score-label">
                        <strong style="color:{accent};">{eticheta}</strong><br/>
                        Scor de risc curent (ultimele 5 min)
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# LEGATURA CU MODULELE COLEGILOR
# Fiecare functie incearca modulul real. Daca nu e gata inca, foloseste o
# varianta demonstrativa si noteaza asta, ca sa apara un avertisment pe ecran.
# Cand toate modulele sunt gata, nu trebuie schimbat nimic aici.
# ==============================================================================

DEMO_NETWORK = {
    "ssid": "Polihack-Echipa",
    "bssid": "aa:bb:cc:11:22:33",
    "auth": "WPA2-Personal",
    "encryption": "CCMP",
    "signal": 85,
    "channel": 6,
}

missing_modules = set()


def call_real(module_name, function_name, *args):
    """Apeleaza functia reala; ridica LookupError daca modulul nu e gata."""
    try:
        module = __import__(module_name)
        return getattr(module, function_name)(*args)
    except (ImportError, AttributeError, NotImplementedError):
        missing_modules.add(module_name)
        raise LookupError(module_name)


def get_connection():
    try:
        return call_real("wifi_scanner", "current_connection")
    except LookupError:
        return DEMO_NETWORK
    except Exception as error:  # de exemplu, Locatia e oprita in Windows
        st.session_state.scanner_error = str(error)
        return None


def get_known():
    """Retelele invatate, ca dictionar ssid -> amprenta."""
    try:
        known = call_real("fingerprint", "load_known")
    except LookupError:
        known = st.session_state.get("demo_known", {})
    if isinstance(known, list):  # acceptam si o lista de amprente
        known = {item.get("ssid"): item for item in known if isinstance(item, dict)}
    return known or {}


def learn_network(network):
    try:
        call_real("fingerprint", "learn", network)
    except LookupError:
        st.session_state.setdefault("demo_known", {})[network["ssid"]] = {
            "ssid": network["ssid"],
            "bssids": [network["bssid"]],
            "auth": network.get("auth"),
            "encryption": network.get("encryption"),
        }


def check_network(network):
    try:
        return call_real("twin_detector", "check_current", network)
    except LookupError:
        known = get_known().get(network["ssid"])
        if known is None:
            return {"trusted": None, "reasons": ["Rețeaua nu a fost învățată încă."]}
        if network["bssid"] in known.get("bssids", []):
            return {"trusted": True, "reasons": ["Routerul și securitatea corespund amprentei salvate."]}
        return {"trusted": False, "reasons": ["Același nume, dar alt router decât cel învățat."]}


def simulate_attack():
    try:
        call_real("simulator", "simulate_evil_twin")
    except LookupError:
        log_event("wifi", "wifi_open_clone",
                  "[SIMULARE] Polihack-Echipa apare și fără parolă",
                  "Polihack-Echipa", "de:ad:be:ef:00:01")


# ==============================================================================
# TEXTE PE INTELESUL ORICUI
# ==============================================================================

LEVELS = {
    "verde": {"color": "#16a34a", "soft": "#dcfce7", "title": "Ești în siguranță",
              "text": "Nu am găsit semne de rețea falsă."},
    "galben": {"color": "#d97706", "soft": "#fef3c7", "title": "Atenție",
               "text": "În jur există o rețea suspectă. Nu te conecta la rețele fără parolă."},
    "rosu": {"color": "#dc2626", "soft": "#fee2e2", "title": "Pericol",
             "text": "Rețeaua pare falsă. TwinGuard te poate deconecta automat."},
}

EVENT_NAMES = {
    "wifi_duplicate": "Rețea dublată",
    "wifi_open_clone": "Clonă fără parolă",
    "wifi_fingerprint_mismatch": "Router necunoscut",
    "dns_mismatch": "Adrese de site false",
    "cert_mismatch": "Certificat fals",
    "auto_disconnect": "Deconectare automată",
}


def event_label(event_type):
    return EVENT_NAMES.get(event_type, event_type or "necunoscut")


def short_time(value):
    try:
        moment = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return value or ""
    if moment.date() == datetime.now().date():
        return moment.strftime("%H:%M:%S")
    return moment.strftime("%d.%m %H:%M")


def security_text(auth):
    if not auth:
        return "necunoscută"
    if "open" in auth.lower() or "deschis" in auth.lower():
        return "fără parolă"
    return f"cu parolă ({auth})"


# ==============================================================================
# ASPECT
# ==============================================================================

st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 1200px;}
.tg-risk-card {position:relative; isolation:isolate; overflow:hidden; min-height:390px; padding:18px 20px 16px; border-radius:18px; color:#f4f4f5; background:linear-gradient(155deg,#151923 0%,#0b0d12 72%); border:1px solid rgba(255,255,255,.1); box-shadow:0 16px 42px rgba(0,0,0,.2);}
.tg-risk-head {position:relative; z-index:1; display:flex; align-items:center; justify-content:space-between; gap:8px;}
.tg-risk-kicker {font-size:12px; letter-spacing:.12em; text-transform:uppercase; color:#a1a1aa;}
.tg-risk-live {display:inline-flex; align-items:center; gap:6px; color:#d4d4d8; font-size:11px;}
.tg-risk-live::before {content:""; width:7px; height:7px; border-radius:50%; background:#22c55e; box-shadow:0 0 10px #22c55e;}
.tg-risk-visual {position:relative; width:min(100%,280px); aspect-ratio:1; margin:0 auto -12px;}
.tg-risk-visual svg {display:block; width:100%; height:100%; overflow:visible;}
.tg-risk-orbit {fill:none; stroke:rgba(255,255,255,.08); stroke-width:1;}
.tg-risk-center {position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; padding-bottom:8px; text-align:center;}
.tg-risk-total {font-size:11px; letter-spacing:.2em; color:#a1a1aa;}
.tg-risk-number {font-size:54px; font-weight:750; letter-spacing:-.06em; line-height:1.05; font-variant-numeric:tabular-nums;}
.tg-risk-denom {font-size:16px; font-weight:500; color:#71717a; letter-spacing:0;}
.tg-risk-title {margin-top:5px; font-size:13px; font-weight:650;}
.tg-risk-copy {position:relative; z-index:1; text-align:center; color:#a1a1aa; font-size:12px; line-height:1.45; min-height:34px;}
.tg-risk-track {height:6px; overflow:hidden; margin:12px 0 14px; border-radius:99px; background:rgba(255,255,255,.09);}
.tg-risk-track > span {display:block; height:100%; border-radius:inherit; transition:width .5s ease;}
.tg-risk-footer {display:flex; align-items:center; justify-content:space-between; gap:10px; padding-top:11px; border-top:1px solid rgba(255,255,255,.09);}
.tg-risk-footer-label {font-size:11px; color:#a1a1aa;}
.tg-risk-footer-value {font-size:13px; font-weight:650; color:#f4f4f5;}
@media (prefers-reduced-motion: reduce) {.tg-risk-track > span {transition:none;} .tg-beam::before,.tg-beam::after {animation:none;}}

/* === BORDER BEAM (portat din 21st.dev / border-beam.tsx) === */
@property --beam-angle {
    syntax: "<angle>";
    initial-value: 0deg;
    inherits: false;
}

@keyframes tg-beam-spin {
    to { --beam-angle: 360deg; }
}

.tg-beam {
    position: relative;
    isolation: isolate;
}

/* Raza luminoasă care aleargă pe contur */
.tg-beam::before {
    content: "";
    position: absolute;
    inset: 0;
    border-radius: inherit;
    padding: 2px;
    background: conic-gradient(
        from var(--beam-angle),
        transparent 0%,
        transparent 55%,
        var(--beam-c1, #22c55e) 70%,
        var(--beam-c2, #3b82f6) 82%,
        #ffffff 90%,
        var(--beam-c1, #22c55e) 95%,
        transparent 100%
    );
    -webkit-mask:
        linear-gradient(#fff 0 0) content-box,
        linear-gradient(#fff 0 0);
    -webkit-mask-composite: xor;
    mask:
        linear-gradient(#fff 0 0) content-box,
        linear-gradient(#fff 0 0);
    mask-composite: exclude;
    animation: tg-beam-spin 3.2s linear infinite;
    pointer-events: none;
    z-index: 2;
}

/* Glow-ul difuz din spatele conturului */
.tg-beam::after {
    content: "";
    position: absolute;
    inset: -2px;
    border-radius: inherit;
    background: conic-gradient(
        from var(--beam-angle),
        transparent 0%,
        transparent 62%,
        var(--beam-c1, #22c55e) 78%,
        var(--beam-c2, #3b82f6) 90%,
        transparent 100%
    );
    filter: blur(18px);
    opacity: 0.35;
    animation: tg-beam-spin 3.2s linear infinite;
    pointer-events: none;
    z-index: -1;
}
</style>
""", unsafe_allow_html=True)


# ==============================================================================
# BARA LATERALA: ACTIUNI
# ==============================================================================

settings = load_settings()

with st.sidebar:
    st.title("🛡️ TwinGuard")
    st.caption("Protecție împotriva rețelelor Wi-Fi false")

    st.subheader("Acțiuni")
    if st.button("💾 Învață rețeaua curentă", width="stretch", type="primary"):
        network = get_connection()
        if network:
            try:
                learn_network(network)
                st.toast(f"Rețeaua „{network['ssid']}” a fost salvată ca de încredere.", icon="✅")
            except ValueError:
                st.toast(f"„{network['ssid']}” e salvată deja cu altă securitate. "
                         "Poate fi o clonă: nu am învățat-o.", icon="🚨")
        else:
            st.toast("Conectează-te mai întâi la o rețea Wi-Fi.", icon="⚠️")

    def save_toggle(name):
        current = load_settings()
        current[name] = st.session_state[name]
        save_settings(current)

    st.toggle("🛡️ Protecție automată", value=settings["protection_on"],
              key="protection_on", on_change=save_toggle, args=("protection_on",),
              help="Deconectează laptopul când apare un pericol grav.")
    st.toggle("🎭 Mod demonstrativ", value=settings["demo_mode"],
              key="demo_mode", on_change=save_toggle, args=("demo_mode",),
              help="Deconectarea doar se simulează. Oprește-l după demo.")

    st.divider()
    st.subheader("Demo")
    if st.button("🧪 Simulează Evil Twin", width="stretch"):
        simulate_attack()
        st.toast("[SIMULARE] A fost generată o alertă Evil Twin.", icon="🧪")

    st.divider()
    with st.expander("Ce înseamnă punctele"):
        for event_type, points in POINTS.items():
            if points:
                mark = " · deconectează" if event_type in SEVERE else ""
                st.markdown(f"**{points}** — {event_label(event_type)}{mark}")


# ==============================================================================
# ECRANUL PRINCIPAL (se reimprospateaza singur la 3 secunde)
# ==============================================================================

@st.fragment(run_every=3)
def live_view():
    missing_modules.clear()
    st.session_state.pop("scanner_error", None)

    events = read_events()
    score = risk_score(events)
    level = risk_level(score)
    style = LEVELS[level]
    threats = current_threats(events)
    network = get_connection()
    settings_now = load_settings()
    render_hero(score, level, settings_now["protection_on"])

    # --- Antet ---
    left, right = st.columns([3, 2], vertical_alignment="bottom")
    left.markdown("## Starea conexiunii")
    badges = []
    badges.append(":green-badge[Protecție PORNITĂ]" if settings_now["protection_on"]
                  else ":red-badge[Protecție OPRITĂ]")
    if settings_now["demo_mode"]:
        badges.append(":orange-badge[Mod demonstrativ]")
    right.markdown(" ".join(badges) + f"  \n:gray[Actualizat la {datetime.now():%H:%M:%S}]")

    # --- Scorul si reteaua curenta ---
    score_col, network_col = st.columns([2, 3], gap="large")

    with score_col:
        # Două inele de puncte, inspirate de graficul radial din componenta React.
        outer_dots = []
        inner_dots = []
        for count, radius, target in ((36, 112, outer_dots), (28, 91, inner_dots)):
            for index in range(count):
                angle = (index / count) * 2 * math.pi - math.pi / 2
                x = 140 + radius * math.cos(angle)
                y = 140 + radius * math.sin(angle)
                color = "#5A8CEF" if radius == 112 else "#4B7A63"
                target.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.4" fill="{color}" opacity=".8"/>')
        dots_svg = "".join(outer_dots + inner_dots)
        safe_score = max(0, min(100, int(score)))
        st.markdown(f"""
        <div class="tg-risk-card tg-beam" style="--beam-c1:{style['color']}; --beam-c2:#5A8CEF;">
          <div class="tg-risk-head">
            <div class="tg-risk-kicker">Scor de risc</div>
            <div class="tg-risk-live">Monitorizare live</div>
          </div>
          <div class="tg-risk-visual" aria-label="Scor de risc {safe_score} din 100">
            <svg viewBox="0 0 280 280" aria-hidden="true">
              <circle class="tg-risk-orbit" cx="140" cy="140" r="112" />
              <circle class="tg-risk-orbit" cx="140" cy="140" r="91" />
              {dots_svg}
            </svg>
            <div class="tg-risk-center">
              <div class="tg-risk-total">RISC TOTAL</div>
              <div class="tg-risk-number" style="color:{style['color']}">{safe_score}<span class="tg-risk-denom"> / 100</span></div>
              <div class="tg-risk-title" style="color:{style['color']}">{style['title']}</div>
            </div>
          </div>
          <div class="tg-risk-copy">{style['text']}</div>
          <div class="tg-risk-track"><span style="width:{safe_score}%; background:{style['color']}; box-shadow:0 0 12px {style['color']};"></span></div>
          <div class="tg-risk-footer">
            <span class="tg-risk-footer-label">Interval analizat</span>
            <span class="tg-risk-footer-value">Ultimele 5 minute</span>
          </div>
        </div>
        """, unsafe_allow_html=True)

    with network_col, st.container(border=True):
        st.markdown("**📡 Rețeaua la care ești conectat**")
        if network is None:
            error = st.session_state.get("scanner_error")
            st.info(error or "Laptopul nu este conectat la nicio rețea Wi-Fi.")
        else:
            verdict = check_network(network)
            trusted = verdict.get("trusted")
            st.markdown(f"### {network.get('ssid') or 'rețea ascunsă'}")
            st.markdown(f"**Parolă:** {security_text(network.get('auth'))}  \n"
                        f"**Semnal:** {network.get('signal', '–')}%  \n"
                        f"**Router (BSSID):** `{network.get('bssid', '–')}`")
            if trusted is True:
                st.success("✅ **De încredere**")
            elif trusted is None:
                st.warning("❓ **Necunoscută** — nu ai învățat această rețea")
            else:
                st.error("🚨 **Suspectă**")
            for reason in verdict.get("reasons", []):
                st.markdown(f"- {reason}")

    # --- Comparatia retea reala / clona ---
    st.markdown("### 🔍 Rețeaua reală și clona ei")
    clone = next((e for e in reversed(events)
                  if e.get("type") in ("wifi_open_clone", "wifi_duplicate",
                                       "wifi_fingerprint_mismatch")), None)
    if clone is None:
        st.info("Nu a fost detectată nicio copie a rețelelor tale.")
    else:
        known = get_known().get(clone.get("ssid"), {})
        is_sim = "[SIMULARE]" in (clone.get("message") or "")
        real_col, fake_col = st.columns(2, gap="large")
        with real_col, st.container(border=True):
            st.markdown("#### ✅ Rețeaua pe care o cunoști")
            st.markdown(f"**Nume:** {clone.get('ssid') or '–'}")
            st.markdown(f"**Parolă:** {security_text(known.get('auth') or 'WPA2-Personal')}")
            routers = ", ".join(f"`{b}`" for b in known.get("bssids", [])) or "neînvățat încă"
            st.markdown(f"**Router:** {routers}")
        with fake_col, st.container(border=True):
            st.markdown("#### 🚨 Clona detectată" + (" [SIMULARE]" if is_sim else ""))
            st.markdown(f"**Nume:** {clone.get('ssid') or '–'} — *identic, ca să te păcălească*")
            if clone.get("type") == "wifi_open_clone":
                st.markdown("**Parolă:** :red[**fără parolă** — oricine se poate conecta]")
            else:
                st.markdown("**Parolă:** aceeași securitate")
            st.markdown(f"**Router:** :red[**necunoscut**] `{clone.get('bssid') or '–'}`")
            st.caption(f"Văzută la {short_time(clone.get('time'))}")

    # --- Istoricul alertelor ---
    st.markdown("### 📋 Istoricul alertelor")
    m1, m2, m3 = st.columns(3)
    m1.metric("Alerte în total", len(events))
    m2.metric("Pericole grave (ultimele 5 min)", len(threats))
    m3.metric("Deconectări automate",
              sum(1 for e in events if e.get("type") == "auto_disconnect"))

    if events:
        rows = [{
            "Ora": short_time(e.get("time")),
            "Gravitate": "🔴 Grav" if e.get("type") in SEVERE
                         else ("🛡️ Reacție" if e.get("type") == "auto_disconnect" else "🟡 Avertisment"),
            "Ce s-a întâmplat": event_label(e.get("type")),
            "Detalii": e.get("message") or "",
            "Rețea": e.get("ssid") or "",
        } for e in reversed(events[-200:])]
        st.dataframe(rows, width="stretch", hide_index=True)
    else:
        st.caption("Nu există alerte înregistrate.")

    if missing_modules:
        st.caption("ℹ️ Date demonstrative pentru modulele încă neterminate: "
                   + ", ".join(sorted(missing_modules)))


live_view()
