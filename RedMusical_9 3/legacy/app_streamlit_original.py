import os
import uuid

import networkx as nx
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from neo4j import GraphDatabase

st.set_page_config(page_title="Red Musical", page_icon="🎵", layout="wide")

# =====================================================================
# PALETA SPOTIFY
# =====================================================================
VERDE = "#1DB954"
VERDE_CLARO = "#1ED760"
NEGRO = "#121212"
SUPERFICIE = "#181818"
SUPERFICIE_2 = "#282828"
TEXTO = "#FFFFFF"
TEXTO_SEC = "#B3B3B3"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stApp {{
    font-family: 'Outfit', sans-serif !important;
}}
.stApp {{
    background: radial-gradient(1200px 600px at 10% -10%, #1b3a28 0%, {NEGRO} 55%) fixed;
    color: {TEXTO};
}}
.block-container {{ padding-top: .6rem; padding-bottom: 4rem; max-width: 1280px; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stSidebar"] {{ background: #000; border-right: 1px solid {SUPERFICIE_2}; }}

h1 {{ font-weight: 800 !important; letter-spacing: -0.5px; }}
h2, h3 {{ color: {TEXTO}; font-weight: 700 !important; letter-spacing: -0.2px; }}
.sec-title {{
    font-size: 1.45rem; font-weight: 700; margin: 2.2rem 0 1.1rem 0;
    padding-left: 14px; border-left: 5px solid {VERDE};
}}
.sec-title.first {{ margin-top: .6rem; }}
.hero-title {{
    font-size: 2.6rem; font-weight: 800; margin: -1.6rem 0 1.4rem 0; line-height: 1.1;
    background: linear-gradient(90deg, #fff 30%, {VERDE_CLARO});
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}}
.hero-sub {{ color: {TEXTO_SEC}; font-size: 1.05rem; margin: .3rem 0 1.6rem 0; }}

/* Pestanas grandes y separadas */
.stTabs [data-baseweb="tab-list"] {{
    gap: 22px; background: rgba(24,24,24,.85); padding: 20px 26px; border-radius: 26px;
    flex-wrap: wrap; margin-bottom: 2.4rem; border: 1px solid #243028;
    backdrop-filter: blur(6px);
}}
.stTabs [data-baseweb="tab"] {{
    height: 68px; padding: 0 40px; border-radius: 999px; background: {SUPERFICIE_2};
    color: {TEXTO_SEC}; font-size: 1.3rem; font-weight: 700; transition: all .25s ease;
    margin: 4px 0;
}}
.stTabs [data-baseweb="tab"]:hover {{ background: #3a3a3a; color: #fff; transform: translateY(-2px); }}
.stTabs [aria-selected="true"] {{ background: {VERDE} !important; color: #000 !important; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}
.stTabs [data-baseweb="tab-panel"] {{ padding-top: .6rem; }}

/* Tarjetas por seccion */
div[data-testid="stVerticalBlockBorderWrapper"] {{
    background: {SUPERFICIE}; border: 1px solid {SUPERFICIE_2} !important;
    border-radius: 20px !important; padding: 12px 10px;
}}

/* Inputs */
.stTextInput input, .stSelectbox div[data-baseweb="select"] > div,
.stNumberInput input, .stTextArea textarea {{
    background: {SUPERFICIE_2} !important; border: 1px solid #3a3a3a !important;
    border-radius: 12px !important; color: #fff !important; min-height: 48px;
}}
.stTextInput input:focus {{ border-color: {VERDE} !important; box-shadow: 0 0 0 1px {VERDE} !important; }}
label, .stSelectbox label, .stTextInput label {{ color: {TEXTO_SEC} !important; font-weight: 500 !important; }}

/* Botones */
.stButton > button, .stFormSubmitButton > button {{
    background: {VERDE}; color: #000; font-weight: 700; border: none; border-radius: 999px;
    padding: .7rem 2.2rem; font-size: 1rem; min-height: 50px; transition: all .2s ease;
}}
.stButton > button:hover, .stFormSubmitButton > button:hover {{
    background: {VERDE_CLARO}; transform: scale(1.04); color: #000;
    box-shadow: 0 8px 24px rgba(29,185,84,.35);
}}
.stButton > button:active {{ transform: scale(.97); }}
.btn-peligro .stButton > button {{ background: #e22134; color: #fff; }}
.btn-peligro .stButton > button:hover {{ background: #ff3b4e; color: #fff; box-shadow: 0 8px 24px rgba(226,33,52,.35); }}

/* Pills (roles) */
[data-testid="stPills"] button, [data-testid="stPillsInput"] button {{
    background: {SUPERFICIE_2}; border-radius: 999px; border: 1px solid #3a3a3a; color: #fff;
}}
[data-testid="stPills"] button[aria-checked="true"], [data-testid="stPills"] button[kind="pillsActive"] {{
    background: {VERDE}; color: #000; border-color: {VERDE};
}}

/* Tablas */
[data-testid="stDataFrame"] {{ border-radius: 14px; overflow: hidden; border: 1px solid {SUPERFICIE_2}; }}

.sep {{ height: 28px; }}
.hint {{ color: {TEXTO_SEC}; font-size: .95rem; margin-bottom: .8rem; }}

/* Tabla de ofertas sin scroll */
.tabla-ofertas {{ width: 100%; border-collapse: separate; border-spacing: 0 10px; }}
.tabla-ofertas th {{
    text-align: left; color: {TEXTO_SEC}; font-weight: 600; padding: 4px 18px;
    font-size: .95rem; text-transform: capitalize;
}}
.tabla-ofertas td {{
    background: {SUPERFICIE_2}; padding: 16px 18px; vertical-align: top; font-size: 1rem;
    word-break: break-word;
}}
.tabla-ofertas td:first-child {{ border-radius: 14px 0 0 14px; font-weight: 600; }}
.tabla-ofertas td:last-child {{ border-radius: 0 14px 14px 0; }}
.chip {{
    display: inline-block; background: rgba(29,185,84,.15); color: {VERDE_CLARO};
    border: 1px solid rgba(29,185,84,.4); padding: 3px 12px; border-radius: 999px;
    margin: 2px 4px 2px 0; font-size: .9rem;
}}

/* Tira de nivel */
.nivel-wrap {{ display:flex; gap:10px; margin: 6px 0 4px 0; }}
.nivel-dot {{
    flex:1; text-align:center; padding: 10px 4px; border-radius: 12px; background: {SUPERFICIE_2};
    color: {TEXTO_SEC}; font-size:.9rem; font-weight:600; position:relative; cursor: help;
    border: 1px solid #3a3a3a; transition: all .2s;
}}
.nivel-dot.on {{ background: {VERDE}; color:#000; border-color:{VERDE}; }}
.nivel-dot:hover {{ transform: translateY(-3px); }}
.nivel-dot:hover::after {{
    content: attr(data-tip); position:absolute; bottom: 118%; left:50%; transform: translateX(-50%);
    background:#000; color:{VERDE_CLARO}; padding:6px 12px; border-radius:8px; white-space:nowrap;
    font-size:.85rem; border:1px solid {VERDE}; z-index: 50;
}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# =====================================================================
# ANIMACIONES (musicos de trazo) -> libreria_musica.py
# =====================================================================
from libreria_musica import (ANIM_CSS, ESCENAS, escena_html, muñeco, edificio, ecualizador,
                             vinilo, partitura, estrella, notas, escena_vinculo,
                             guitarra_electrica, violin, teclado, bateria, microfono,
                             tornamesa, trompeta, escena_vinculo_html)
V = VERDE_CLARO


@st.dialog("Accion exitosa", width="small")
def mostrar_exito(escena, titulo_msg, detalle):
    components.html(escena_html(escena, 200), height=215)
    st.markdown(
        f"<h2 style='text-align:center;color:{VERDE_CLARO};margin:.4rem 0 .2rem'>{titulo_msg}</h2>"
        f"<p style='text-align:center;color:{TEXTO_SEC};margin-bottom:1rem'>{detalle}</p>",
        unsafe_allow_html=True)
    if st.button("Continuar", use_container_width=True, key="cerrar_modal"):
        st.rerun()


# =====================================================================
# OCEANO PROFUNDO (verde y negro) - inicio y fondo de la app
# =====================================================================
def oceano_html(con_bienvenida=True):
    burb = "".join(
        f'<span class="bub" style="left:{(i*37)%100}%;width:{6+(i*7)%16}px;height:{6+(i*7)%16}px;'
        f'animation-duration:{9+(i*3)%11}s;animation-delay:-{(i*2.3)%12}s"></span>' for i in range(34))
    plancton = "".join(
        f'<span class="pl" style="left:{(i*53)%100}%;top:{(i*29)%100}%;animation-delay:-{(i*1.7)%9}s;'
        f'animation-duration:{5+(i*2)%7}s"></span>' for i in range(46))
    simb = ["&#9835;", "&#9834;", "&#9833;", "&#9836;"]
    flot = "".join(
        f'<span class="nt" style="left:{(i*43+7)%96}%;font-size:{22+(i*9)%34}px;'
        f'animation-duration:{9+(i*2)%9}s;animation-delay:-{(i*2.9)%14}s">{simb[i%4]}</span>' for i in range(20))
    rayos = "".join(
        f'<span class="ray" style="left:{8+i*15}%;animation-delay:-{i*1.4}s;'
        f'transform:rotate({-14+i*5}deg);opacity:{.10+(i%3)*.05}"></span>' for i in range(7))
    bienv = ""
    if con_bienvenida:
        bienv = """<div class="bienv"><div class="bnota">&#9835;</div>
        <h2>¡Bienvenido!</h2><p>Tu red profesional de la industria musical te espera</p></div>"""
    return f"""
<style>
html,body{{margin:0;height:100%;overflow:hidden;font-family:'Outfit',system-ui,sans-serif;color:#fff;background:#020805}}
.mar{{position:relative;height:100vh;width:100%;overflow:hidden;
  background:linear-gradient(180deg,#0f3b25 0%,#0a2a1a 22%,#06170f 52%,#030b07 78%,#010403 100%)}}
.mar::after{{content:"";position:absolute;inset:0;pointer-events:none;
  background:radial-gradient(ellipse at 50% 110%,rgba(0,0,0,.85),transparent 60%),
             radial-gradient(ellipse at 50% -10%,rgba(30,215,96,.28),transparent 55%)}}
.ray{{position:absolute;top:-20%;width:90px;height:140%;transform-origin:top center;z-index:1;
  background:linear-gradient(180deg,rgba(30,215,96,.55),rgba(30,215,96,0) 80%);filter:blur(14px);
  animation:rayo 9s ease-in-out infinite alternate}}
@keyframes rayo{{from{{opacity:.05;margin-left:-30px}}to{{opacity:.28;margin-left:40px}}}}
.cap{{position:absolute;left:-10%;width:120%;height:140px;z-index:1;opacity:.5}}
.cap svg{{width:100%;height:100%;animation:oleaje 11s ease-in-out infinite alternate}}
@keyframes oleaje{{from{{transform:translateX(-4%)}}to{{transform:translateX(4%)}}}}
.bub{{position:absolute;bottom:-30px;border-radius:50%;z-index:2;
  border:1.5px solid rgba(30,215,96,.7);background:radial-gradient(circle at 30% 30%,rgba(255,255,255,.35),rgba(30,215,96,.08));
  animation:burb linear infinite}}
@keyframes burb{{0%{{transform:translate(0,0) scale(.6);opacity:0}}10%{{opacity:.9}}
  50%{{transform:translate(18px,-55vh) scale(1)}}100%{{transform:translate(-14px,-115vh) scale(1.15);opacity:0}}}}
.pl{{position:absolute;width:3px;height:3px;border-radius:50%;background:#1ED760;z-index:2;
  box-shadow:0 0 8px #1ED760,0 0 18px rgba(30,215,96,.7);animation:plancton ease-in-out infinite alternate}}
@keyframes plancton{{from{{opacity:.1;transform:translate(0,0)}}to{{opacity:.95;transform:translate(14px,-22px)}}}}
.nt{{position:absolute;bottom:-60px;color:#1ED760;z-index:3;opacity:0;text-shadow:0 0 14px rgba(30,215,96,.8);
  animation:nota linear infinite}}
@keyframes nota{{0%{{transform:translate(0,0) rotate(0);opacity:0}}12%{{opacity:.8}}
  55%{{transform:translate(44px,-55vh) rotate(18deg)}}100%{{transform:translate(-34px,-118vh) rotate(-14deg);opacity:0}}}}
.fondo{{position:absolute;bottom:0;left:0;width:100%;height:170px;z-index:2;opacity:.9}}
.centro{{position:absolute;top:43%;left:50%;transform:translate(-50%,-50%);z-index:6;text-align:center;width:92%;animation:sale .6s ease 2.7s forwards}}
@keyframes sale{{to{{opacity:0;transform:translate(-50%,-60%)}}}}
.disco{{width:104px;height:104px;margin:0 auto 22px;border-radius:50%;
  background:radial-gradient(circle,#0b0f0c 0 22%,#1ED760 23% 27%,#0b0f0c 28% 44%,#1DB954 45% 47%,#0b0f0c 48%);
  box-shadow:0 0 50px rgba(30,215,96,.55);animation:giro 5s linear infinite}}
@keyframes giro{{to{{transform:rotate(360deg)}}}}
h1{{margin:0;font-size:clamp(2.2rem,6vw,4rem);font-weight:800;letter-spacing:-1px;text-shadow:0 6px 40px rgba(0,0,0,.7)}}
h1 span{{color:#1ED760}}
.sub{{color:#9fc7b0;margin:12px 0 26px;font-size:1.1rem}}
.barra{{width:min(360px,70%);height:6px;background:rgba(255,255,255,.12);border-radius:999px;margin:0 auto;overflow:hidden}}
.barra i{{display:block;height:100%;width:0;background:linear-gradient(90deg,#1DB954,#1ED760);border-radius:999px;
  box-shadow:0 0 14px #1ED760;animation:carga 2.6s ease-in-out forwards}}
@keyframes carga{{to{{width:100%}}}}
.bienv{{position:absolute;inset:0;z-index:4;pointer-events:none;display:flex;flex-direction:column;align-items:center;justify-content:flex-start;padding-top:12vh;
  text-align:center;background:transparent;opacity:0;
  animation:bv .8s ease 2.8s forwards}}
@keyframes bv{{to{{opacity:1}}}}
.bnota{{font-size:76px;color:#1ED760;text-shadow:0 0 40px #1ED760;animation:latido 1.4s ease-in-out infinite}}
@keyframes latido{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.18)}}}}
.bienv h2{{font-size:clamp(2.2rem,7vw,4.2rem);margin:6px 0 0;font-weight:800}}
.bienv p{{font-size:1.2rem;margin:10px 0 0;color:#bfe9cf}}
</style>
<div class="mar">
  {rayos}
  <div class="cap" style="top:6%"><svg viewBox="0 0 1200 140" preserveAspectRatio="none"><path d="M0 70 C150 20 300 120 450 70 S750 20 900 70 S1100 110 1200 60 L1200 140 L0 140Z" fill="#1ED760" opacity=".08"/></svg></div>
  <div class="cap" style="top:34%;opacity:.35"><svg viewBox="0 0 1200 140" preserveAspectRatio="none"><path d="M0 60 C200 110 350 10 600 60 S1000 110 1200 50 L1200 140 L0 140Z" fill="#1DB954" opacity=".1"/></svg></div>
  <svg class="fondo" viewBox="0 0 1200 170" preserveAspectRatio="none">
    <path d="M0 170 L0 120 C80 100 120 140 220 110 C320 80 380 130 480 100 C600 64 680 120 800 96 C920 70 1020 124 1200 90 L1200 170Z" fill="#010403"/>
    <path d="M0 170 L0 146 C140 126 260 160 420 138 C600 112 760 160 940 136 C1060 120 1140 140 1200 130 L1200 170Z" fill="#000" opacity=".9"/>
  </svg>
  {burb}{plancton}{flot}
  <div class="centro"><div class="disco"></div><h1>Red <span>Musical</span></h1>
    <div class="sub">Sumergiendote en la red profesional de la musica...</div>
    <div class="barra"><i></i></div></div>
  {bienv}
</div>
"""


# CSS de fondo oceanico para toda la app (detras de las tarjetas)
OCEANO_APP_CSS = """
<style>
.stApp::before{
  content:"";position:fixed;inset:0;z-index:0;pointer-events:none;
  background:
    radial-gradient(900px 500px at 15% -5%,rgba(30,215,96,.22),transparent 60%),
    radial-gradient(800px 600px at 95% 15%,rgba(29,185,84,.12),transparent 60%),
    radial-gradient(1000px 500px at 50% 115%,rgba(30,215,96,.14),transparent 60%);
  animation:deriva 16s ease-in-out infinite alternate}
@keyframes deriva{from{transform:translateY(0) scale(1)}to{transform:translateY(-18px) scale(1.05)}}
.stApp::after{
  content:"";position:fixed;inset:0;z-index:0;pointer-events:none;opacity:.55;
  background-image:
    radial-gradient(2px 2px at 12% 22%,#1ED760,transparent),radial-gradient(2px 2px at 28% 74%,#1ED760,transparent),
    radial-gradient(1.5px 1.5px at 44% 38%,#1DB954,transparent),radial-gradient(2px 2px at 61% 84%,#1ED760,transparent),
    radial-gradient(1.5px 1.5px at 78% 18%,#1ED760,transparent),radial-gradient(2px 2px at 90% 58%,#1DB954,transparent),
    radial-gradient(1.5px 1.5px at 6% 62%,#1DB954,transparent),radial-gradient(2px 2px at 70% 46%,#1ED760,transparent);
  animation:brilla 4s ease-in-out infinite alternate}
@keyframes brilla{from{opacity:.15}to{opacity:.7}}
.main .block-container{position:relative;z-index:1}
</style>
"""


# =====================================================================
# ESTADO: inicio -> acceso (conexion) -> app
# =====================================================================
for k, v in (("intro_vista", False), ("conectado", False), ("bienvenida", False)):
    st.session_state.setdefault(k, v)

if not st.session_state["intro_vista"]:
    # El oceano se pinta directamente en la pagina (position:fixed) para cubrir TODA la pantalla.
    _oc = oceano_html(True)
    _css, _body = _oc.split("</style>", 1)
    _css = _css.replace("<style>", "")
    _css = _css.replace("html,body{", ".oc-html-body{").replace(".mar{", ".oc-mar{")
    _body = _body.replace('<div class="mar">', '<div class="oc-mar">')
    st.markdown(f"""
    <style>
      header[data-testid="stHeader"],[data-testid="stSidebar"],[data-testid="collapsedControl"]{{display:none !important}}
      .stApp{{background:#010403 !important}}
      .block-container{{max-width:100% !important;padding:0 !important}}
      {_css}
      .oc-wrap{{position:fixed;inset:0;z-index:1}}
      .oc-wrap .oc-mar{{position:absolute;inset:0;height:100%}}
      /* boton Entrar: centrado, por encima del oceano */
      .st-key-btn_entrar{{position:fixed !important;left:0;right:0;top:64%;z-index:50;
          display:flex;justify-content:center;width:100% !important}}
      .st-key-btn_entrar button{{min-width:300px;font-size:1.2rem;padding:1rem 2.8rem;
          box-shadow:0 0 44px rgba(30,215,96,.6);animation:pulsa 2s ease-in-out infinite}}
      @keyframes pulsa{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.05)}}}}
    </style>
    <div class="oc-wrap">{_body}</div>
    """, unsafe_allow_html=True)
    if st.button("Entrar a la app", key="btn_entrar"):
        st.session_state["intro_vista"] = True
        st.rerun()
    st.stop()

st.markdown(OCEANO_APP_CSS, unsafe_allow_html=True)

# =====================================================================
# CABECERA
# =====================================================================
st.markdown('<p class="hero-title">Red profesional de la industria musical</p>', unsafe_allow_html=True)

# =====================================================================
# CONEXION A NEO4J  (pantalla de acceso centrada, sin barra lateral)
# =====================================================================
st.markdown("""<style>[data-testid="stSidebar"],[data-testid="collapsedControl"]{display:none !important}</style>""",
            unsafe_allow_html=True)


@st.cache_resource
def get_driver(uri, user, pwd):
    return GraphDatabase.driver(uri, auth=(user, pwd))


def pantalla_acceso():
    st.markdown("<div style='height:7vh'></div>", unsafe_allow_html=True)
    _, centro, _ = st.columns([1, 1.25, 1])
    with centro:
        with st.container(border=True):
            st.markdown(
                f"<div style='text-align:center;padding:10px 0 4px'>"
                f"<div style='font-size:46px;color:{VERDE_CLARO};text-shadow:0 0 26px {VERDE}'>&#9835;</div>"
                f"<h2 style='margin:.2rem 0 .2rem'>Conectate a tu red</h2>"
                f"<p style='color:{TEXTO_SEC};margin:0 0 1rem'>Ingresa tus datos de Neo4j para entrar al escenario.</p></div>",
                unsafe_allow_html=True)
            uri = st.text_input("URI", os.getenv("NEO4J_URI", "bolt://localhost:7687"), key="acc_uri")
            user = st.text_input("Usuario", os.getenv("NEO4J_USER", "neo4j"), key="acc_user")
            pwd = st.text_input("Password", os.getenv("NEO4J_PASSWORD", ""), type="password", key="acc_pwd")
            espacio(8)
            if st.button("Conectar", use_container_width=True, key="btn_acceso"):
                if not pwd:
                    st.warning("Ingresa el password de Neo4j.")
                else:
                    try:
                        drv = get_driver(uri, user, pwd)
                        drv.verify_connectivity()
                        st.session_state.update(conectado=True, bienvenida=True,
                                                n_uri=uri, n_user=user, n_pwd=pwd)
                        st.rerun()
                    except Exception as e:
                        st.error(f"No se pudo conectar: {e}")
    st.stop()


if not st.session_state["conectado"]:
    pantalla_acceso()

driver = get_driver(st.session_state["n_uri"], st.session_state["n_user"], st.session_state["n_pwd"])


def q(cypher, **params):
    try:
        with driver.session() as s:
            return s.run(cypher, **params).data()
    except Exception as e:
        st.error(f"Error en la consulta: {e}")
        return []


def titulo(texto, primero=False):
    clase = "sec-title first" if primero else "sec-title"
    st.markdown(f'<div class="{clase}">{texto}</div>', unsafe_allow_html=True)


def espacio(px=24):
    st.markdown(f'<div style="height:{px}px"></div>', unsafe_allow_html=True)


def limpiar_cols(df):
    """Quita guiones bajos de los encabezados y capitaliza."""
    df = df.copy()
    df.columns = [str(c).replace("_", " ").capitalize() for c in df.columns]
    return df


def show(rows, empty="Sin resultados."):
    if rows:
        st.dataframe(limpiar_cols(pd.DataFrame(rows)), use_container_width=True, hide_index=True)
    else:
        st.info(empty)


def done(escena, titulo_msg, detalle):
    """Guarda el modal animado para mostrarlo tras el rerun."""
    st.session_state["modal"] = (escena, titulo_msg, detalle)
    st.rerun()


def new_id(prefix):
    return f"{prefix}{uuid.uuid4().hex[:6]}"


def options(label, key="id", name="nombre"):
    rows = q(f"MATCH (n:{label}) RETURN n.{key} AS k, n.{name} AS v ORDER BY v")
    return {r["k"]: r["v"] for r in rows}


def pick(label, opts, key):
    return st.selectbox(label, list(opts.keys()), format_func=lambda k: opts[k], key=key)


def path_text(nodes, rels):
    out = str(nodes[0])
    for r, n in zip(rels, nodes[1:]):
        out += f" -[{r}]- {n}"
    return out


USERS = options("Usuario")
EMPRESAS = options("Empresa")
OFERTAS = options("Oferta", name="titulo")
HABS = options("Habilidad", key="nombre")
PROYS = options("Proyecto")

# Mensaje de bienvenida (una sola vez) y modal de accion exitosa
if st.session_state.pop("bienvenida", False):
    st.toast("¡Bienvenido a la Red Musical! Que suene la conexion.", icon="🎵")
    st.balloons()

if "modal" in st.session_state:
    esc, tit, det = st.session_state.pop("modal")
    mostrar_exito(esc, tit, det)

ROLES_BASE = ["Productor", "Productora", "DJ", "Cantante", "Guitarrista", "Compositora",
              "Ingeniera de sonido", "Baterista", "Bajista", "Pianista", "Manager", "Otro"]

NIVELES = {1: "Aficionado", 2: "Amateur", 3: "Intermedio", 4: "Profesional", 5: "Maestro"}

tabs = st.tabs([
    "Usuarios", "Vinculos", "Empresas y ofertas", "Postulaciones",
    "Caminos", "Recomendaciones", "Analitica", "Analisis global",
])

# =====================================================================
# 1. USUARIOS
# =====================================================================
with tabs[0]:
    with st.container(border=True):
        titulo("Crear usuario", primero=True)
        c1, c2 = st.columns(2, gap="large")
        nombre = c1.text_input("Nombre", key="c_nombre")
        ciudad = c2.text_input("Ciudad", key="c_ciudad")
        email = c1.text_input("Email", key="c_email")
        espacio(6)
        st.markdown("**Rol**")
        rol = st.pills("Selecciona un rol", ROLES_BASE, key="c_rol", label_visibility="collapsed")
        otro_rol = ""
        if rol == "Otro":
            otro_rol = st.text_input("Escribe el rol", key="c_otro_rol")
        espacio(8)
        if st.button("Crear usuario", key="btn_crear_u"):
            rol_final = otro_rol if rol == "Otro" else (rol or "")
            if not nombre:
                st.warning("Escribe al menos el nombre.")
            else:
                q("CREATE (:Usuario {id:$id, nombre:$n, rol:$r, ciudad:$c, email:$e})",
                  id=new_id("U"), n=nombre, r=rol_final, c=ciudad, e=email)
                for k in ("c_nombre", "c_ciudad", "c_email", "c_rol", "c_otro_rol"):
                    st.session_state.pop(k, None)
                done("usuario", "¡Usuario creado con exito!", f"{nombre} ya hace parte de la red.")

    espacio(26)
    with st.container(border=True):
        titulo("Consultar usuarios", primero=True)
        data = q("""MATCH (u:Usuario)
                    RETURN u.id AS id, u.nombre AS nombre, u.rol AS rol,
                           u.ciudad AS ciudad, u.email AS email ORDER BY nombre""")
        f1, f2 = st.columns([3, 2], gap="large")
        buscar = f1.text_input("Buscar", placeholder="Nombre, ciudad, email...", key="buscar_u")
        roles_exist = sorted({d["rol"] for d in data if d.get("rol")})
        filtro_rol = f2.selectbox("Filtrar por rol", ["Todos"] + roles_exist, key="filtro_rol")
        df = pd.DataFrame(data)
        if not df.empty:
            if buscar:
                m = df.apply(lambda r: buscar.lower() in " ".join(map(str, r.values)).lower(), axis=1)
                df = df[m]
            if filtro_rol != "Todos":
                df = df[df["rol"] == filtro_rol]
            st.caption(f"{len(df)} usuario(s) encontrados")
            st.dataframe(limpiar_cols(df), use_container_width=True, hide_index=True, height=360)
        else:
            st.info("Aun no hay usuarios registrados.")

    espacio(26)
    cA, cB = st.columns(2, gap="large")
    with cA:
        with st.container(border=True):
            titulo("Actualizar usuario", primero=True)
            if USERS:
                uid = pick("Usuario", USERS, "upd_user")
                st.markdown("**Nuevo rol**")
                n_rol = st.pills("Nuevo rol", ROLES_BASE, key="n_rol", label_visibility="collapsed")
                g1, g2 = st.columns(2)
                n_ciudad = g1.text_input("Nueva ciudad", key="n_ciudad")
                n_email = g2.text_input("Nuevo email", key="n_email")
                espacio(6)
                if st.button("Actualizar", key="btn_upd"):
                    cambios = {k: v for k, v in
                               {"rol": n_rol, "ciudad": n_ciudad, "email": n_email}.items() if v}
                    if cambios:
                        q("MATCH (u:Usuario {id:$id}) SET u += $c", id=uid, c=cambios)
                        done("actualiza", "¡Usuario actualizado!", "Los cambios se guardaron correctamente.")
                    else:
                        st.warning("Escribe o selecciona al menos un campo.")
    with cB:
        with st.container(border=True):
            titulo("Eliminar usuario", primero=True)
            if USERS:
                did = pick("Usuario a eliminar", USERS, "del_user")
                st.markdown('<p class="hint">Se eliminara el usuario junto con todas sus relaciones.</p>',
                            unsafe_allow_html=True)
                st.markdown('<div class="btn-peligro">', unsafe_allow_html=True)
                if st.button("Eliminar", key="btn_del"):
                    q("MATCH (u:Usuario {id:$id}) DETACH DELETE u", id=did)
                    done("borrar", "Usuario eliminado", "Se borro junto con todas sus relaciones.")
                st.markdown('</div>', unsafe_allow_html=True)

# =====================================================================
# 2. VINCULOS
# =====================================================================
with tabs[1]:
    c1, c2 = st.columns(2, gap="large")

    with c1:
        with st.container(border=True):
            titulo("Conectividad entre usuarios", primero=True)
            if USERS:
                a = pick("Usuario A", USERS, "con_a")
                b = pick("Usuario B", USERS, "con_b")
                espacio(6)
                if st.button("Conectar", key="btn_conectar"):
                    if a == b:
                        st.warning("Elige dos usuarios distintos.")
                    else:
                        q("""MATCH (a:Usuario {id:$a}), (b:Usuario {id:$b})
                             WHERE NOT (a)-[:CONECTA_CON]-(b)
                             CREATE (a)-[:CONECTA_CON {desde: date().year}]->(b)""", a=a, b=b)
                        done("conexion", "¡Conexion exitosa!",
                             f"{USERS[a]} y {USERS[b]} ahora estan conectados.")
        espacio(26)
        with st.container(border=True):
            titulo("Usuario trabaja en empresa", primero=True)
            if USERS and EMPRESAS:
                u = pick("Usuario", USERS, "tr_u")
                e = pick("Empresa", EMPRESAS, "tr_e")
                cargo = st.text_input("Cargo", key="tr_cargo")
                espacio(6)
                if st.button("Vincular empresa", key="btn_trabaja"):
                    q("""MATCH (u:Usuario {id:$u}), (e:Empresa {id:$e})
                         MERGE (u)-[r:TRABAJA_EN]->(e) SET r.cargo = $c""", u=u, e=e, c=cargo)
                    done("trabajo", "¡Vinculo laboral registrado!",
                         f"{USERS[u]} ahora trabaja en {EMPRESAS[e]}.")

    with c2:
        with st.container(border=True):
            titulo("Habilidades del usuario", primero=True)
            nueva_h = st.text_input("Crear habilidad nueva (opcional)", key="nueva_h")
            if st.button("Crear habilidad", key="btn_crear_h") and nueva_h:
                q("MERGE (:Habilidad {nombre:$n})", n=nueva_h)
                done("habilidad", "¡Habilidad creada!", f"'{nueva_h}' ya esta disponible.")
            if USERS and HABS:
                espacio(10)
                u = pick("Usuario", USERS, "hab_u")
                h = pick("Habilidad", HABS, "hab_h")
                nivel_txt = st.select_slider("Nivel", options=list(NIVELES.values()),
                                             value="Intermedio", key="hab_nivel")
                nivel = {v: k for k, v in NIVELES.items()}[nivel_txt]
                tira = "".join(
                    f'<div class="nivel-dot {"on" if i <= nivel else ""}" data-tip="{NIVELES[i]}">{i}</div>'
                    for i in range(1, 6))
                st.markdown(f'<div class="nivel-wrap">{tira}</div>', unsafe_allow_html=True)
                espacio(6)
                if st.button("Agregar habilidad", key="btn_asigna_h"):
                    q("""MATCH (u:Usuario {id:$u}), (h:Habilidad {nombre:$h})
                         MERGE (u)-[r:TIENE_HABILIDAD]->(h) SET r.nivel = $n""", u=u, h=h, n=nivel)
                    done("habilidad", "¡Habilidad agregada!",
                         f"{USERS[u]} ahora domina {h} a nivel {nivel_txt}.")

    espacio(30)
    st.markdown('<div class="sec-title first" style="font-size:1.8rem">Creacion y vinculacion de proyectos al usuario</div>',
                unsafe_allow_html=True)
    p1, p2 = st.columns(2, gap="large")
    with p1:
        with st.container(border=True):
            titulo("Crear proyecto", primero=True)
            pn = st.text_input("Nombre del proyecto", key="pn")
            pt = st.selectbox("Tipo", ["single", "EP", "album"], key="pt")
            espacio(6)
            if st.button("Crear proyecto", key="btn_crear_p") and pn:
                q("CREATE (:Proyecto {id:$id, nombre:$n, tipo:$t, anio:date().year})",
                  id=new_id("P"), n=pn, t=pt)
                st.session_state.pop("pn", None)
                done("proyecto", "¡Proyecto creado con exito!", f"'{pn}' ya esta en construccion.")
    with p2:
        with st.container(border=True):
            titulo("Vincular usuario a proyecto", primero=True)
            if USERS and PROYS:
                u = pick("Usuario", USERS, "pro_u")
                p = pick("Proyecto", PROYS, "pro_p")
                espacio(6)
                if st.button("Vincular proyecto", key="btn_vincula_p"):
                    q("""MATCH (u:Usuario {id:$u}), (p:Proyecto {id:$p})
                         MERGE (u)-[:PARTICIPA_EN]->(p)""", u=u, p=p)
                    done("vinculo", "¡Vinculacion exitosa!",
                         f"{USERS[u]} ahora participa en {PROYS[p]}.")
            else:
                st.info("Crea un proyecto para poder vincularlo.")

# =====================================================================
# 3. EMPRESAS Y OFERTAS
# =====================================================================
with tabs[2]:
    c1, c2 = st.columns(2, gap="large")

    with c1:
        with st.container(border=True):
            titulo("Registro de empresa", primero=True)
            en = st.text_input("Nombre", key="en")
            et = st.selectbox("Tipo", ["label", "estudio", "festival", "otro"], key="et")
            ec = st.text_input("Ciudad", key="ec")
            espacio(6)
            if st.button("Registrar", key="btn_reg_emp") and en:
                q("CREATE (:Empresa {id:$id, nombre:$n, tipo:$t, ciudad:$c})",
                  id=new_id("E"), n=en, t=et, c=ec)
                for k in ("en", "ec"):
                    st.session_state.pop(k, None)
                done("empresa", "¡Empresa registrada!", f"{en} ya tiene escenario en la red.")
        espacio(26)
        with st.container(border=True):
            titulo("Publicacion de ofertas", primero=True)
            if EMPRESAS:
                e = pick("Empresa", EMPRESAS, "of_e")
                ot = st.text_input("Titulo de la oferta", key="ot")
                otipo = st.selectbox("Tipo", ["concierto", "sesion", "colaboracion"], key="otipo")
                espacio(6)
                if st.button("Publicar", key="btn_pub") and ot:
                    q("""MATCH (e:Empresa {id:$e})
                         CREATE (e)-[:PUBLICA]->(:Oferta {id:$id, titulo:$t, tipo:$tp})""",
                      e=e, id=new_id("O"), t=ot, tp=otipo)
                    st.session_state.pop("ot", None)
                    done("oferta", "¡Oferta publicada!", f"'{ot}' ya esta visible para los artistas.")

    with c2:
        with st.container(border=True):
            titulo("Habilidades requeridas", primero=True)
            if OFERTAS and HABS:
                o = pick("Oferta", OFERTAS, "req_o")
                h = pick("Habilidad", HABS, "req_h")
                espacio(6)
                if st.button("Anadir requisito", key="btn_req"):
                    q("""MATCH (o:Oferta {id:$o}), (h:Habilidad {nombre:$h})
                         MERGE (o)-[:REQUIERE]->(h)""", o=o, h=h)
                    done("requisito", "¡Requisito anadido!", f"{h} ahora es requisito de la oferta.")

    espacio(30)
    with st.container(border=True):
        titulo("Ofertas publicadas", primero=True)
        filas = q("""MATCH (e:Empresa)-[:PUBLICA]->(o:Oferta)
                     OPTIONAL MATCH (o)-[:REQUIERE]->(h:Habilidad)
                     RETURN e.nombre AS empresa, o.titulo AS oferta, o.tipo AS tipo,
                            collect(h.nombre) AS habilidades
                     ORDER BY empresa""")
        if filas:
            cuerpo = ""
            for f in filas:
                chips = "".join(f'<span class="chip">{h}</span>' for h in f["habilidades"]) or "-"
                cuerpo += (f'<tr><td style="width:20%">{f["empresa"]}</td>'
                           f'<td style="width:34%">{f["oferta"]}</td>'
                           f'<td style="width:14%">{f["tipo"]}</td><td>{chips}</td></tr>')
            st.markdown(
                '<table class="tabla-ofertas"><thead><tr><th>Empresa</th><th>Oferta</th>'
                f'<th>Tipo</th><th>Habilidades requeridas</th></tr></thead><tbody>{cuerpo}</tbody></table>',
                unsafe_allow_html=True)
        else:
            st.info("Aun no hay ofertas publicadas.")

# =====================================================================
# 4. POSTULACIONES
# =====================================================================
with tabs[3]:
    with st.container(border=True):
        titulo("Postularse a una oferta", primero=True)
        if USERS and OFERTAS:
            c1, c2 = st.columns(2, gap="large")
            with c1:
                u = pick("Usuario", USERS, "post_u")
            with c2:
                o = pick("Oferta", OFERTAS, "post_o")
            espacio(6)
            if st.button("Postular", key="btn_post"):
                q("""MATCH (u:Usuario {id:$u}), (o:Oferta {id:$o})
                     MERGE (u)-[r:POSTULA_A]->(o)
                     ON CREATE SET r.fecha = date(), r.estado = 'enviada'""", u=u, o=o)
                done("postula", "¡Postulacion enviada!",
                     f"{USERS[u]} se postulo a '{OFERTAS[o]}'.")
    espacio(26)
    with st.container(border=True):
        titulo("Postulaciones registradas", primero=True)
        show(q("""MATCH (u:Usuario)-[r:POSTULA_A]->(o:Oferta)<-[:PUBLICA]-(e:Empresa)
                  RETURN u.nombre AS usuario, o.titulo AS oferta, e.nombre AS empresa,
                         toString(r.fecha) AS fecha, r.estado AS estado
                  ORDER BY fecha DESC"""))

# =====================================================================
# 5. CAMINOS
# =====================================================================
with tabs[4]:
    with st.container(border=True):
        titulo("Camino entre un usuario y...", primero=True)
        modo = st.radio("Destino", ["otro usuario", "una empresa", "una oferta"],
                        horizontal=True, label_visibility="collapsed")
        if USERS:
            c1, c2 = st.columns(2, gap="large")
            with c1:
                origen = pick("Origen (usuario)", USERS, "cam_o")
            with c2:
                if modo == "otro usuario":
                    destino = pick("Destino (usuario)", USERS, "cam_d_u")
                    label, tipo_anim = "Usuario", "usuario"
                elif modo == "una empresa" and EMPRESAS:
                    destino = pick("Destino (empresa)", EMPRESAS, "cam_d_e")
                    label, tipo_anim = "Empresa", "empresa"
                elif modo == "una oferta" and OFERTAS:
                    destino = pick("Destino (oferta)", OFERTAS, "cam_d_o")
                    label, tipo_anim = "Oferta", "oferta"
                else:
                    destino, label, tipo_anim = None, "", ""
            espacio(6)
            if destino and st.button("Buscar camino mas corto", key="btn_camino"):
                rows = q(f"""MATCH (a:Usuario {{id:$a}}), (b:{label} {{id:$b}})
                             WHERE a <> b
                             MATCH p = shortestPath((a)-[*..8]-(b))
                             RETURN [n IN nodes(p) | coalesce(n.nombre, n.titulo)] AS nodos,
                                    [r IN relationships(p) | type(r)] AS rels,
                                    length(p) AS saltos""", a=origen, b=destino)
                if rows:
                    st.success(f"Saltos: {rows[0]['saltos']}")
                    st.code(path_text(rows[0]["nodos"], rows[0]["rels"]))
                else:
                    st.warning("No hay camino entre esos nodos.")

    espacio(26)
    with st.container(border=True):
        titulo("Contactos en comun", primero=True)
        if len(USERS) > 1:
            c1, c2 = st.columns(2, gap="large")
            with c1:
                x = pick("Profesional 1", USERS, "cc_a")
            with c2:
                y = pick("Profesional 2", USERS, "cc_b")
            espacio(6)
            if st.button("Ver contactos en comun", key="btn_cc"):
                res = q("""MATCH (a:Usuario {id:$a})-[:CONECTA_CON]-(c:Usuario)-[:CONECTA_CON]-(b:Usuario {id:$b})
                           WHERE a <> b
                           RETURN DISTINCT c.nombre AS contacto, c.rol AS rol""", a=x, b=y)
                espacio(10)
                t, anim = st.columns([3, 1], gap="large")
                with t:
                    show(res, "No tienen contactos en comun.")
                with anim:
                    components.html(escena_vinculo_html(), height=160)

# =====================================================================
# 6. RECOMENDACIONES
# =====================================================================
def mini_musico(tipo):
    """Mini animaciones: instrumentos que tocan solos + muñequito feliz de pie."""
    if tipo == "contactos":
        cont = ('<g class="meet-a">' + muñeco(120, 40, .72, saluda=True) + '</g><g class="meet-b">'
                + muñeco(280, 40, .72, flip=True, saluda=True) + '</g>'
                '<path class="fl beat" d="M200 52 C190 34 166 44 200 74 C234 44 210 34 200 52Z"/>')
    elif tipo == "empleos":
        cont = (edificio(280, 22, .95) + guitarra_electrica(120, 90, .34, -18)
                + muñeco(200, 44, .6, saluda=True, salta=True) + notas([(170, 40), (232, 30)], 22))
    else:
        cont = (violin(110, 90, .55) + teclado(180, 70, .55) + muñeco(70, 40, .55, saluda=True)
                + notas([(190, 44), (228, 30)], 22))
    return (ANIM_CSS + '<div style="background:radial-gradient(circle at 50% 30%,#10241a,#0b0f0c);'
            'border-radius:16px;height:150px;border:1px solid #1f2a23">'
            f'<svg viewBox="0 0 400 170">{cont}</svg></div>')


with tabs[5]:
    if USERS:
        with st.container(border=True):
            titulo("Recomendar para", primero=True)
            uid = pick("Usuario", USERS, "rec_u")
        espacio(20)
        r1, r2, r3 = st.tabs(["Contactos", "Empleos", "Colaboradores"])

        with r1:
            a1, a2 = st.columns([3, 1], gap="large")
            with a2:
                components.html(mini_musico("contactos"), height=160)
            with a1:
                st.caption("Amigos de amigos que aun no estan conectados contigo.")
                show(q("""MATCH (u:Usuario {id:$id})-[:CONECTA_CON]-(c:Usuario)-[:CONECTA_CON]-(rec:Usuario)
                          WHERE rec <> u AND NOT (u)-[:CONECTA_CON]-(rec)
                          RETURN rec.nombre AS recomendado, rec.rol AS rol,
                                 count(DISTINCT c) AS contactos_en_comun,
                                 collect(DISTINCT c.nombre) AS a_traves_de
                          ORDER BY contactos_en_comun DESC""", id=uid))

        with r2:
            a1, a2 = st.columns([3, 1], gap="large")
            with a2:
                components.html(mini_musico("empleos"), height=160)
            with a1:
                st.caption("Ofertas que piden tus habilidades; pesan tambien tus contactos en la empresa.")
                show(q("""MATCH (u:Usuario {id:$id})-[:TIENE_HABILIDAD]->(h:Habilidad)<-[:REQUIERE]-(o:Oferta)<-[:PUBLICA]-(e:Empresa)
                          WHERE NOT (u)-[:POSTULA_A]->(o)
                          WITH u, o, e, collect(h.nombre) AS cumples
                          MATCH (o)-[:REQUIERE]->(req:Habilidad)
                          WITH u, o, e, cumples, count(req) AS requeridas
                          OPTIONAL MATCH (u)-[:CONECTA_CON]-(c:Usuario)-[:TRABAJA_EN]->(e)
                          RETURN o.titulo AS oferta, e.nombre AS empresa,
                                 cumples AS habilidades_que_cumples, requeridas,
                                 round(100.0 * size(cumples) / requeridas) AS compatibilidad_pct,
                                 count(DISTINCT c) AS contactos_en_empresa
                          ORDER BY compatibilidad_pct DESC, contactos_en_empresa DESC""", id=uid))

        with r3:
            a1, a2 = st.columns([3, 1], gap="large")
            with a2:
                components.html(mini_musico("colabora"), height=160)
            with a1:
                st.caption("Usuarios con habilidades que tu no tienes, ordenados por cercania en la red.")
                show(q("""MATCH (u:Usuario {id:$id}), (rec:Usuario)-[:TIENE_HABILIDAD]->(h:Habilidad)
                          WHERE rec <> u AND NOT (u)-[:TIENE_HABILIDAD]->(h)
                          WITH u, rec, collect(h.nombre) AS complementarias
                          OPTIONAL MATCH p = shortestPath((u)-[:CONECTA_CON*..4]-(rec))
                          RETURN rec.nombre AS colaborador, rec.rol AS rol,
                                 complementarias, length(p) AS distancia
                          ORDER BY size(complementarias) DESC, distancia""", id=uid))

# =====================================================================
# 7. ANALITICA
# =====================================================================
def barras_animadas(datos, etiqueta_x, etiqueta_y, uid_graf):
    """Barras horizontales que se llenan en tiempo real; se repiten al hacer clic."""
    if not datos:
        return ""
    mx = max(v for _, v in datos) or 1
    filas = ""
    for i, (k, v) in enumerate(datos):
        pct = round(100 * v / mx, 1)
        filas += (f'<div class="fila"><div class="et">{k}</div>'
                  f'<div class="pista"><div class="barra" data-w="{pct}" data-v="{v}" '
                  f'style="transition-delay:{i * 0.12}s"><span class="val">0</span></div></div></div>')
    return f"""
    <style>
    body{{margin:0;font-family:'Outfit',sans-serif;color:#fff;background:transparent}}
    .caja{{background:#181818;border:1px solid #282828;border-radius:18px;padding:22px 22px 14px}}
    .tit{{display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;color:#b3b3b3;font-size:.9rem}}
    .rep{{background:{VERDE};color:#000;border:0;border-radius:999px;padding:7px 18px;font-weight:700;cursor:pointer;
        font-family:inherit}}
    .rep:hover{{background:{VERDE_CLARO}}}
    .fila{{display:flex;align-items:center;gap:14px;margin-bottom:14px}}
    .et{{width:150px;font-size:.95rem;font-weight:600;text-align:right;color:#e8e8e8}}
    .pista{{flex:1;background:#282828;border-radius:999px;height:28px;overflow:hidden}}
    .barra{{width:0;height:100%;background:linear-gradient(90deg,{VERDE},{VERDE_CLARO});border-radius:999px;
        transition:width 1.6s cubic-bezier(.2,.8,.2,1);display:flex;align-items:center;justify-content:flex-end;
        padding-right:12px;box-sizing:border-box;min-width:34px}}
    .val{{color:#000;font-weight:800;font-size:.9rem}}
    </style>
    <div class="caja" id="caja-{uid_graf}">
      <div class="tit"><span>{etiqueta_y} por {etiqueta_x}</span></div>
      {filas}
    </div>
    <script>
    function correr(){{
      var bs=document.querySelectorAll('.barra');
      bs.forEach(function(b){{b.style.transition='none';b.style.width='0';b.querySelector('.val').textContent='0';}});
      void document.body.offsetWidth;
      bs.forEach(function(b){{
        b.style.transition='';
        b.style.width=b.dataset.w+'%';
        var meta=parseFloat(b.dataset.v), t0=null, span=b.querySelector('.val');
        function paso(ts){{
          if(!t0) t0=ts; var f=Math.min((ts-t0)/1600,1);
          span.textContent=Math.round(meta*f*10)/10; if(f<1) requestAnimationFrame(paso);
          else span.textContent=meta;
        }}
        requestAnimationFrame(paso);
      }});
    }}
    var obs=new IntersectionObserver(function(es){{es.forEach(function(e){{if(e.isIntersecting){{correr();obs.disconnect();}}}})}},{{threshold:.3}});
    obs.observe(document.getElementById('caja-{uid_graf}'));
    </script>
    """


with tabs[6]:
    edges = q("""MATCH (a:Usuario)-[:CONECTA_CON]-(b:Usuario) WHERE a.id < b.id
                 RETURN a.nombre AS a, b.nombre AS b""")
    G = nx.Graph()
    G.add_nodes_from(r["nombre"] for r in q("MATCH (u:Usuario) RETURN u.nombre AS nombre"))
    G.add_edges_from((e["a"], e["b"]) for e in edges)

    c1, c2 = st.columns(2, gap="large")
    grado = q("""MATCH (u:Usuario)
                 OPTIONAL MATCH (u)-[r:CONECTA_CON]-()
                 RETURN u.nombre AS usuario, count(r) AS conexiones
                 ORDER BY conexiones DESC""")
    pr = nx.pagerank(G) if G.number_of_edges() else {}
    for row in grado:
        row["pagerank"] = round(pr.get(row["usuario"], 0), 4)
    dem = q("""MATCH (:Oferta)-[:REQUIERE]->(h:Habilidad)
               RETURN h.nombre AS habilidad, count(*) AS ofertas
               ORDER BY ofertas DESC""")

    with c1:
        with st.container(border=True):
            titulo("Usuarios mas influyentes", primero=True)
            show(grado)
    with c2:
        with st.container(border=True):
            titulo("Habilidades mas demandadas", primero=True)
            show(dem)

    espacio(40)
    g1, g2 = st.columns(2, gap="large")
    with g1:
        if grado:
            components.html(barras_animadas([(r["usuario"], r["conexiones"]) for r in grado],
                                            "usuario", "Conexiones", "g1"),
                            height=70 + 52 * len(grado))
    with g2:
        if dem:
            components.html(barras_animadas([(r["habilidad"], r["ofertas"]) for r in dem],
                                            "habilidad", "Ofertas", "g2"),
                            height=70 + 52 * len(dem))

    espacio(30)
    with st.container(border=True):
        titulo("Comunidades detectadas (Louvain)", primero=True)
        if G.number_of_edges():
            comms = nx.community.louvain_communities(G, seed=42)
            show([{"comunidad": i + 1, "tamaño": len(c), "miembros": ", ".join(sorted(c))}
                  for i, c in enumerate(sorted(comms, key=len, reverse=True))])
        else:
            st.info("Aun no hay conexiones suficientes.")

# =====================================================================
# 8. ANALISIS GLOBAL
# =====================================================================
with tabs[7]:
    with st.container(border=True):
        titulo("Analisis global", primero=True)
        pregunta = st.selectbox("Selecciona la pregunta", [
            "¿Qué usuarios tienen habilidades similares a las de un profesional?",
            "¿Qué contactos en común tienen dos profesionales?",
            "¿Cuál es la ruta más corta entre un usuario y una empresa?",
            "¿Qué candidatos se recomiendan para una oferta?",
            "¿Qué proyectos comparten tecnologías o miembros?",
            "¿Cuáles son las habilidades más demandadas en las ofertas?",
        ], key="pregunta_global")
    espacio(22)

    with st.container(border=True):
        if pregunta.startswith("¿Qué usuarios") and USERS:
            u = pick("Usuario", USERS, "q1_u")
            espacio(8)
            show(q("""MATCH (a:Usuario {id:$id})-[:TIENE_HABILIDAD]->(h)<-[:TIENE_HABILIDAD]-(b:Usuario)
                      WHERE a <> b
                      RETURN b.nombre AS usuario, collect(h.nombre) AS en_comun, count(h) AS total
                      ORDER BY total DESC""", id=u))

        elif pregunta.startswith("¿Qué contactos") and len(USERS) > 1:
            c1, c2 = st.columns(2, gap="large")
            with c1:
                a = pick("Profesional 1", USERS, "q2_a")
            with c2:
                b = pick("Profesional 2", USERS, "q2_b")
            espacio(8)
            show(q("""MATCH (a:Usuario {id:$a})-[:CONECTA_CON]-(c:Usuario)-[:CONECTA_CON]-(b:Usuario {id:$b})
                      WHERE a <> b RETURN DISTINCT c.nombre AS contacto""", a=a, b=b),
                 "No tienen contactos en comun.")

        elif pregunta.startswith("¿Cuál es la ruta") and USERS and EMPRESAS:
            c1, c2 = st.columns(2, gap="large")
            with c1:
                u = pick("Usuario", USERS, "q3_u")
            with c2:
                e = pick("Empresa", EMPRESAS, "q3_e")
            espacio(8)
            rows = q("""MATCH (a:Usuario {id:$u}), (b:Empresa {id:$e})
                        MATCH p = shortestPath((a)-[*..8]-(b))
                        RETURN [n IN nodes(p) | coalesce(n.nombre, n.titulo)] AS nodos,
                               [r IN relationships(p) | type(r)] AS rels, length(p) AS saltos""",
                     u=u, e=e)
            if rows:
                st.write(f"Saltos: {rows[0]['saltos']}")
                st.code(path_text(rows[0]["nodos"], rows[0]["rels"]))
            else:
                st.info("No hay camino.")

        elif pregunta.startswith("¿Qué candidatos") and OFERTAS:
            o = pick("Oferta", OFERTAS, "q4_o")
            espacio(8)
            show(q("""MATCH (o:Oferta {id:$id})-[:REQUIERE]->(h:Habilidad)
                      MATCH (e:Empresa)-[:PUBLICA]->(o)
                      MATCH (u:Usuario)-[:TIENE_HABILIDAD]->(h)
                      WITH o, e, u, count(DISTINCT h) AS skills_ok
                      OPTIONAL MATCH (u)-[:CONECTA_CON]-(c:Usuario)-[:TRABAJA_EN]->(e)
                      RETURN u.nombre AS candidato, skills_ok AS habilidades_cumplidas,
                             count(DISTINCT c) AS contactos_en_empresa
                      ORDER BY habilidades_cumplidas DESC, contactos_en_empresa DESC""", id=o))

        elif pregunta.startswith("¿Qué proyectos"):
            st.markdown("**Por miembros compartidos**")
            show(q("""MATCH (p1:Proyecto)<-[:PARTICIPA_EN]-(u:Usuario)-[:PARTICIPA_EN]->(p2:Proyecto)
                      WHERE p1.id < p2.id
                      RETURN p1.nombre AS proyecto_1, p2.nombre AS proyecto_2,
                             collect(u.nombre) AS miembros_compartidos"""))
            espacio(18)
            st.markdown("**Por tecnologias (habilidades) compartidas**")
            show(q("""MATCH (p1:Proyecto)<-[:PARTICIPA_EN]-(:Usuario)-[:TIENE_HABILIDAD]->(h:Habilidad)
                            <-[:TIENE_HABILIDAD]-(:Usuario)-[:PARTICIPA_EN]->(p2:Proyecto)
                      WHERE p1.id < p2.id
                      RETURN p1.nombre AS proyecto_1, p2.nombre AS proyecto_2,
                             collect(DISTINCT h.nombre) AS habilidades_compartidas"""))

        elif pregunta.startswith("¿Cuáles son"):
            show(q("""MATCH (:Oferta)-[:REQUIERE]->(h:Habilidad)
                      RETURN h.nombre AS habilidad, count(*) AS ofertas ORDER BY ofertas DESC"""))
