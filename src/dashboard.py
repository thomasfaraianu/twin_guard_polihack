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
from risk_engine import (
    POINTS,
    SEVERE,
    WINDOW_SECONDS,
    current_threats,
    recent_events,
    risk_level,
    risk_score,
)

st.set_page_config(page_title="TwinGuard", page_icon=":material/shield:", layout="wide")


def render_hero(nivel: str, protection_on: bool):
    # Culorile gradientului se adaptează automat la nivelul de risc
    teme = {
        "verde": ("#10b981", "#3b82f6", "#22c55e", "SISTEM SIGUR"),
        "galben": ("#f59e0b", "#ea580c", "#f59e0b", "ATENȚIE — RISC MODERAT"),
        "rosu": ("#ef4444", "#db2777", "#ef4444", "ALERTĂ — POSIBIL EVIL TWIN"),
    }
    grad_from, grad_to, accent, eticheta = teme.get(
        nivel, ("#6366f1", "#a855f7", "#a1a1aa", nivel.upper())
    )
    dot_color = "#22c55e" if protection_on else "#71717a"
    dot_glow = "0 0 8px #22c55e" if protection_on else "none"
    dot_html = (
        f'<span style="display:inline-block; width:8px; height:8px; '
        f"border-radius:50%; background:{dot_color}; box-shadow:{dot_glow}; "
        f'margin-right:8px; vertical-align:middle;"></span>'
    )
    status_pill = (
        f"{dot_html}Protecție automată PORNITĂ"
        if protection_on
        else f"{dot_html}Protecție automată OPRITĂ"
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
            .tg-sdt {{
                display: flex;
                justify-content: center;
                margin: 0 auto;
                cursor: default;
                user-select: none;
            }}
            .tg-sdt-svg {{
                width: min(100%, 520px);
                height: auto;
                overflow: visible;
                display: block;
            }}
            .tg-sdt-text {{
                font-family: 'Poppins', sans-serif;
                font-size: 86px;
                font-weight: 700;
                letter-spacing: -0.03em;
            }}
            .tg-sdt-stroke {{
                stroke-dasharray: 460;
                stroke-dashoffset: 460;
                animation: tg-sdt-draw 1.6s cubic-bezier(0.55, 0.06, 0.35, 1) 0.15s forwards;
            }}
            .tg-sdt-tip {{
                stroke-dasharray: 16 460;
                stroke-dashoffset: 460;
                opacity: 0;
                animation: tg-sdt-tip 1.6s cubic-bezier(0.55, 0.06, 0.35, 1) 0.15s forwards;
            }}
            .tg-sdt-rise {{
                animation: tg-sdt-rise 1.4s cubic-bezier(0.3, 0, 0.2, 1) 0.75s both;
            }}
            .tg-sdt-wave {{
                animation: tg-sdt-wave 2.4s linear infinite;
            }}
            .tg-sdt-hover {{
                transform: translateY(0px);
                transition: transform 0.9s cubic-bezier(0.3, 0, 0.2, 1);
            }}
            .tg-sdt:hover .tg-sdt-hover {{
                transform: translateY(125px);
            }}
            @keyframes tg-sdt-draw {{
                to {{ stroke-dashoffset: 0; }}
            }}
            @keyframes tg-sdt-tip {{
                0%   {{ stroke-dashoffset: 460; opacity: 0; }}
                10%  {{ opacity: 1; }}
                85%  {{ opacity: 1; }}
                100% {{ stroke-dashoffset: -16; opacity: 0; }}
            }}
            @keyframes tg-sdt-rise {{
                0%   {{ transform: translateY(115px); }}
                100% {{ transform: translateY(-15px); }}
            }}
            @keyframes tg-sdt-wave {{
                0%   {{ transform: translateX(0px); }}
                100% {{ transform: translateX(-320px); }}
            }}
            .tg-desc {{
                font-size: 16px;
                color: #a1a1aa;
                margin: 14px auto 26px auto;
                max-width: 560px;
            }}
            /* Carduri mai curate pentru metricele Streamlit de dedesubt */
            div[data-testid="stMetric"] {{
                background: rgba(24, 24, 27, 0.7);
                border: 1px solid rgba(255, 255, 255, 0.08);
                padding: 14px 18px;
                border-radius: 12px;
            }}
            /* Ascunde linkul-ancoră pe care Streamlit îl adaugă titlurilor. */
            div[data-testid="stMarkdownContainer"] h1 a,
            div[data-testid="stMarkdownContainer"] h2 a,
            div[data-testid="stMarkdownContainer"] h3 a {{
                display: none !important;
            }}
        </style>

        <div class="tg-hero">
            <div class="tg-blob"></div>
            <div class="tg-content">
                <div class="tg-pill">{status_pill} &nbsp;•&nbsp; Evil Twin Wi-Fi Defense</div>
                <div class="tg-sdt" aria-label="TwinGuard">
                    <svg class="tg-sdt-svg" viewBox="0 0 640 120" role="img">
                        <defs>
                            <filter id="tg-sdt-glow" x="-10%" y="-20%" width="120%" height="140%">
                                <feGaussianBlur in="SourceGraphic" stdDeviation="3.5" result="halo" />
                                <feMerge>
                                    <feMergeNode in="halo" />
                                    <feMergeNode in="halo" />
                                    <feMergeNode in="SourceGraphic" />
                                </feMerge>
                            </filter>
                            <mask id="tg-sdt-mask" maskUnits="userSpaceOnUse" x="0" y="0" width="640" height="120">
                                <g class="tg-sdt-hover">
                                    <g class="tg-sdt-rise">
                                        <path class="tg-sdt-wave" fill="#ffffff"
                                              d="M0 12 Q80 0 160 12 T320 12 T480 12 T640 12 T800 12 T960 12 T1120 12 T1280 12 L1280 160 L0 160 Z" />
                                    </g>
                                </g>
                            </mask>
                        </defs>
                        <g mask="url(#tg-sdt-mask)">
                            <text class="tg-sdt-text" x="320" y="92" text-anchor="middle" fill="#fafafa">TwinGuard</text>
                        </g>
                        <text class="tg-sdt-text tg-sdt-stroke" x="320" y="92" text-anchor="middle"
                              fill="none" stroke="#fafafa" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">TwinGuard</text>
                        <text class="tg-sdt-text tg-sdt-tip" x="320" y="92" text-anchor="middle"
                              fill="none" stroke="{accent}" stroke-width="3.6" stroke-linecap="round"
                              filter="url(#tg-sdt-glow)">TwinGuard</text>
                    </svg>
                </div>
                <p class="tg-desc">
                    Detectare în timp real a rețelelor Wi-Fi false, verificarea amprentei routerului
                    și deconectare automată înainte ca traficul tău să fie interceptat.
                </p>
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
            return {
                "trusted": True,
                "reasons": ["Routerul și securitatea corespund amprentei salvate."],
            }
        return {
            "trusted": False,
            "reasons": ["Același nume, dar alt router decât cel învățat."],
        }


def simulate_attack():
    try:
        call_real("simulator", "simulate_evil_twin")
    except LookupError:
        network = get_connection() or {}
        ssid = network.get("ssid") or "Polihack-Echipa"
        log_event(
            "wifi",
            "wifi_open_clone",
            f"[SIMULARE] {ssid} apare și fără parolă",
            ssid,
            "de:ad:be:ef:00:01",
        )


def original_name(event, known):
    """Numele retelei invatate pe care o imita evenimentul."""
    ssid = event.get("ssid")
    if event.get("type") != "wifi_lookalike" or not ssid:
        return ssid
    from twin_detector import simplify_name

    return next(
        (name for name in known if simplify_name(name) == simplify_name(ssid)), ssid
    )


def domain_summary():
    """(numar site-uri populare verificate, site-urile personale salvate) sau None."""
    try:
        common_list = call_real(
            "domains", "select_domains", {**load_settings(), "use_history": False}
        )
        personal = call_real("domains", "load_personal_domains")
    except LookupError:
        return None
    return len(common_list), personal


def reset_events():
    events_file = Path(__file__).resolve().parent.parent / "data" / "events.jsonl"
    if events_file.exists():
        events_file.write_text("", encoding="utf-8")
    st.session_state.pop("demo_known", None)


# ==============================================================================
# TEXTE PE INTELESUL ORICUI
# ==============================================================================

LEVELS = {
    "verde": {
        "color": "#16a34a",
        "soft": "#dcfce7",
        "title": "Ești în siguranță",
        "text": "Nu am găsit semne de rețea falsă.",
    },
    "galben": {
        "color": "#d97706",
        "soft": "#fef3c7",
        "title": "Atenție",
        "text": "În jur există o rețea suspectă. Nu te conecta la rețele fără parolă.",
    },
    "rosu": {
        "color": "#dc2626",
        "soft": "#fee2e2",
        "title": "Pericol",
        "text": "Rețeaua pare falsă. TwinGuard te poate deconecta automat.",
    },
}

EVENT_NAMES = {
    "wifi_duplicate": "Rețea dublată",
    "wifi_lookalike": "Nume aproape identic",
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


def group_incidents(events, gap_seconds=WINDOW_SECONDS):
    """Grupeaza alertele repetate in incidente.

    Detectoarele rescriu o alerta la ~10 s cat timp problema exista, ca scorul
    (ultimele 30 s) sa ramana aprins. Alertele cu acelasi tip, aceeasi retea si
    acelasi router, la mai putin de gap_seconds una de alta, sunt un singur
    incident. Fiecare deconectare automata ramane un incident separat.
    Intoarce lista incidentelor, in ordine cronologica.
    """
    incidents = []
    last_by_key = {}
    for event in events:
        try:
            moment = datetime.fromisoformat(event["time"])
        except (KeyError, TypeError, ValueError):
            continue
        key = (event.get("type"), event.get("ssid"), event.get("bssid"))
        incident = last_by_key.get(key)
        if (
            incident is not None
            and event.get("type") != "auto_disconnect"
            and (moment - incident["last"]).total_seconds() <= gap_seconds
        ):
            incident["last"] = moment
            incident["count"] += 1
            incident["message"] = event.get("message") or incident["message"]
            continue
        incident = {
            "type": event.get("type"),
            "ssid": event.get("ssid"),
            "message": event.get("message") or "",
            "first": moment,
            "last": moment,
            "count": 1,
        }
        incidents.append(incident)
        last_by_key[key] = incident
    return incidents


def duration_text(seconds):
    seconds = int(seconds)
    if seconds < 60:
        return f"{seconds} s"
    return f"{seconds // 60} min {seconds % 60:02d} s"


def security_text(auth):
    if not auth:
        return "necunoscută"
    if "open" in auth.lower() or "deschis" in auth.lower():
        return "fără parolă"
    return f"cu parolă ({auth})"


# ==============================================================================
# ASPECT
# ==============================================================================

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');

[data-testid="stMain"] {
    --font: 'Poppins', sans-serif;
    font-family: 'Poppins', sans-serif;
}

[data-testid="stMain"] h1,
[data-testid="stMain"] h2,
[data-testid="stMain"] h3,
[data-testid="stMain"] h4,
[data-testid="stMain"] p,
[data-testid="stMain"] li,
[data-testid="stMain"] [data-testid="stMetricValue"],
[data-testid="stMain"] [data-testid="stMetricLabel"],
[data-testid="stMain"] .tg-hero,
[data-testid="stMain"] .tg-risk-card {
    font-family: 'Poppins', sans-serif;
}
[data-testid="stToolbar"] {
    display: none;
}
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
""",
    unsafe_allow_html=True,
)


# ==============================================================================
# BARA LATERALA: ACTIUNI
# ==============================================================================


@st.fragment(run_every=2)
def cert_attack_panel():
    """Butonul pentru atacul cu certificat fals; starea se actualizeaza la 2 s.

    Atacatorul e simulat (server local), dar detectarea si deconectarea sunt
    cele reale, facute de main.py.
    """
    try:
        remaining = call_real("simulator", "cert_attack_remaining")
    except LookupError:
        return  # simulatorul lipseste: nu aratam butonul

    if remaining is None:
        if st.button(
            "Simulează certificat fals", icon=":material/lock_open:", width="stretch"
        ):
            try:
                call_real("simulator", "start_cert_attack")
                st.toast(
                    "[SIMULARE] Atacator cu certificat fals pornit.",
                    icon=":material/lock_open:",
                )
            except OSError:
                st.toast(
                    "Portul 8443 e ocupat. Închide simulator.py și încearcă din nou.",
                    icon=":material/warning:",
                )
            st.rerun(scope="fragment")
    else:
        st.info(
            f"[SIMULARE] Atac cu certificat fals activ ({remaining} s). "
            "Detectarea durează până la ~10 s; main.py trebuie să fie pornit.",
            icon=":material/lock_open:",
        )
        if st.button("Oprește atacul", icon=":material/stop_circle:", width="stretch"):
            call_real("simulator", "stop_cert_attack")
            st.rerun(scope="fragment")

    if load_settings()["demo_mode"]:
        st.caption(
            ":material/info: Mod demonstrativ pornit: deconectarea va fi doar simulată."
        )


settings = load_settings()

with st.sidebar:
    st.title(":material/shield: TwinGuard")
    st.caption("Protecție împotriva rețelelor Wi-Fi false")

    st.subheader("Acțiuni")
    if st.button(
        "Învață rețeaua curentă",
        icon=":material/bookmark_add:",
        width="stretch",
        type="primary",
    ):
        network = get_connection()
        if network:
            learn_network(network)
            st.toast(
                f"Rețeaua „{network['ssid']}” a fost salvată ca de încredere.",
                icon=":material/check_circle:",
            )
        else:
            st.toast(
                "Conectează-te mai întâi la o rețea Wi-Fi.", icon=":material/warning:"
            )

    def save_toggle(name):
        current = load_settings()
        current[name] = st.session_state[name]
        save_settings(current)

    st.toggle(
        ":material/security: Protecție automată",
        value=settings["protection_on"],
        key="protection_on",
        on_change=save_toggle,
        args=("protection_on",),
        help="Deconectează laptopul când apare un pericol grav.",
    )
    st.toggle(
        ":material/science: Mod demonstrativ",
        value=settings["demo_mode"],
        key="demo_mode",
        on_change=save_toggle,
        args=("demo_mode",),
        help="Deconectarea doar se simulează. Oprește-l după demo.",
    )

    st.divider()
    st.subheader("Site-uri verificate")
    st.toggle(
        ":material/history: Folosește site-urile mele frecvente",
        value=settings.get("use_history", False),
        key="use_history",
        on_change=save_toggle,
        args=("use_history",),
        help=(
            "Citește local istoricul browserului și păstrează doar numele celor mai "
            "vizitate 20 de site-uri și numărul de vizite. Nu păstrăm adrese, căutări "
            "sau parole și nu trimitem istoricul nicăieri."
        ),
    )
    domain_info = domain_summary()
    if domain_info is not None:
        common_count, personal = domain_info
        text = f"Verificăm {common_count} site-uri populare"
        if st.session_state.get("use_history"):
            text += (
                f" + {len(personal)} ale tale"
                if personal
                else " + ale tale (se calculează la următoarea verificare)"
            )
        st.caption(text + ".")
        if personal:

            def forget_my_sites():
                call_real("domains", "forget_personal_domains")
                st.session_state["use_history"] = False
                save_toggle("use_history")

            st.button(
                "Șterge site-urile mele",
                icon=":material/delete:",
                width="stretch",
                on_click=forget_my_sites,
            )

    st.divider()
    st.subheader("Demo")
    if st.button("Simulează Evil Twin", icon=":material/bug_report:", width="stretch"):
        simulate_attack()
        st.toast(
            "[SIMULARE] A fost generată o alertă Evil Twin.",
            icon=":material/bug_report:",
        )

    cert_attack_panel()

    if st.button(
        "Resetează istoricul", icon=":material/delete_sweep:", width="stretch"
    ):
        reset_events()
        st.toast("Istoricul de alerte a fost golit.", icon=":material/delete_sweep:")
        st.rerun()

    st.divider()
    with st.expander("Ce înseamnă punctele", icon=":material/info:"):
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
    render_hero(level, settings_now["protection_on"])

    # --- Antet ---
    left, right = st.columns([3, 2], vertical_alignment="bottom")
    left.markdown("## Starea conexiunii")
    badges = []
    badges.append(
        ":green-badge[Protecție PORNITĂ]"
        if settings_now["protection_on"]
        else ":red-badge[Protecție OPRITĂ]"
    )
    if settings_now["demo_mode"]:
        badges.append(":orange-badge[Mod demonstrativ]")
    right.markdown(
        " ".join(badges) + f"  \n:gray[Actualizat la {datetime.now():%H:%M:%S}]"
    )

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
                target.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.4" fill="{color}" opacity=".8"/>'
                )
        dots_svg = "".join(outer_dots + inner_dots)
        safe_score = max(0, min(100, int(score)))
        st.markdown(
            f"""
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
            <span class="tg-risk-footer-value">Ultimele 30 de secunde</span>
          </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    with network_col, st.container(border=True):
        st.markdown("**:material/wifi: Rețeaua la care ești conectat**")
        if network is None:
            error = st.session_state.get("scanner_error")
            st.info(
                error or "Laptopul nu este conectat la nicio rețea Wi-Fi.",
                icon=":material/wifi_off:",
            )
        else:
            verdict = check_network(network)
            trusted = verdict.get("trusted")
            st.markdown(f"### {network.get('ssid') or 'rețea ascunsă'}")
            st.markdown(
                f"**Parolă:** {security_text(network.get('auth'))}  \n"
                f"**Semnal:** {network.get('signal', '–')}%  \n"
                f"**Router (BSSID):** `{network.get('bssid', '–')}`"
            )
            if trusted is True:
                st.success("**De încredere**", icon=":material/verified_user:")
            elif trusted is None:
                st.warning(
                    "**Necunoscută** — nu ai învățat această rețea",
                    icon=":material/help:",
                )
            else:
                st.error("**Suspectă**", icon=":material/gpp_bad:")
            for reason in verdict.get("reasons", []):
                st.markdown(f"- {reason}")

    # --- Comparatia retea reala / clona ---
    st.markdown("### :material/compare_arrows: Rețeaua reală și clona ei")
    # doar clonele din ultimele 30 de secunde (ca scorul); intai cea a retelei curente
    clone_types = (
        "wifi_open_clone",
        "wifi_duplicate",
        "wifi_lookalike",
        "wifi_fingerprint_mismatch",
    )
    clones = [
        e for e in reversed(recent_events(events)) if e.get("type") in clone_types
    ]
    current_ssid = network.get("ssid") if network else None
    clone = next(
        (e for e in clones if original_name(e, get_known()) == current_ssid), None
    ) or (clones[0] if clones else None)
    if clone is None:
        st.info(
            "Nu a fost detectată nicio copie a rețelelor tale.",
            icon=":material/check_circle:",
        )
    else:
        real_name = original_name(clone, get_known())
        known = get_known().get(real_name, {})
        lookalike = clone.get("type") == "wifi_lookalike"
        is_sim = "[SIMULARE]" in (clone.get("message") or "")
        real_col, fake_col = st.columns(2, gap="large")
        with real_col, st.container(border=True):
            st.markdown(
                "#### :green[:material/verified_user:] Rețeaua pe care o cunoști"
            )
            st.markdown(f"**Nume:** {real_name or '–'}")
            st.markdown(
                f"**Parolă:** {security_text(known.get('auth') or 'WPA2-Personal')}"
            )
            routers = (
                ", ".join(f"`{b}`" for b in known.get("bssids", [])) or "neînvățat încă"
            )
            st.markdown(f"**Router:** {routers}")
        with fake_col, st.container(border=True):
            st.markdown(
                "#### :red[:material/gpp_bad:] Clona detectată"
                + (" [SIMULARE]" if is_sim else "")
            )
            similarity = "aproape identic" if lookalike else "identic"
            st.markdown(
                f"**Nume:** {clone.get('ssid') or '–'} — *{similarity}, ca să te păcălească*"
            )
            if clone.get("type") == "wifi_open_clone":
                st.markdown(
                    "**Parolă:** :red[**fără parolă** — oricine se poate conecta]"
                )
            elif lookalike:
                st.markdown("**Atenție:** nu e rețeaua ta, verifică numele literă cu literă")
            else:
                st.markdown("**Parolă:** aceeași securitate")
            st.markdown(
                f"**Router:** :red[**necunoscut**] `{clone.get('bssid') or '–'}`"
            )
            st.caption(f"Văzută la {short_time(clone.get('time'))}")

    # --- Istoricul alertelor ---
    st.markdown("### :material/history: Istoricul alertelor")
    incidents = group_incidents(events)
    now = datetime.now()

    def is_active(incident):
        return (now - incident["last"]).total_seconds() <= WINDOW_SECONDS

    m1, m2, m3 = st.columns(3)
    m1.metric("Incidente", len(incidents))
    m2.metric(
        "Pericole grave active",
        sum(1 for i in incidents if i["type"] in SEVERE and is_active(i)),
    )
    m3.metric(
        "Deconectări automate",
        sum(1 for i in incidents if i["type"] == "auto_disconnect"),
    )

    if incidents:
        st.caption(
            f"Se afișează cele mai recente {min(10, len(incidents))} incidente din "
            f"{len(incidents)}. O alertă repetată cât timp problema există "
            "este un singur incident."
        )
        rows = [
            {
                "De la": short_time(i["first"].isoformat()),
                "Până la": short_time(i["last"].isoformat()),
                "Durată": duration_text((i["last"] - i["first"]).total_seconds()),
                "Gravitate": (
                    "GRAV"
                    if i["type"] in SEVERE
                    else ("REACȚIE" if i["type"] == "auto_disconnect" else "AVERTISMENT")
                ),
                "Ce s-a întâmplat": event_label(i["type"]),
                "Detalii": i["message"],
                "Rețea": i["ssid"] or "",
                "Stare": "ACTIV" if is_active(i) else "încheiat",
            }
            for i in reversed(incidents[-10:])
        ]
        st.dataframe(rows, width="stretch", hide_index=True)
    else:
        st.caption("Nu există alerte înregistrate.")

    if missing_modules:
        st.caption(
            ":material/info: Date demonstrative pentru modulele încă neterminate: "
            + ", ".join(sorted(missing_modules))
        )


live_view()
