import hmac
import time
from pathlib import Path

import streamlit as st

import tema_preto as tp

AQUI = Path(__file__).parent


def _favicon():
    try:
        from PIL import Image

        return Image.open(AQUI / "assets" / "favicon.png")
    except Exception:
        return "🏦"


# O layout muda conforme o estado: login centralizado / painel em tela larga.
_logado = st.session_state.get("logado", False)
st.set_page_config(
    page_title="PRICING AD",
    page_icon=_favicon(),
    layout="wide" if _logado else "centered",
    initial_sidebar_state="expanded",
)

if "logado" not in st.session_state:
    st.session_state.logado = False
if "usuario_atual" not in st.session_state:
    st.session_state.usuario_atual = None
if "tema_claro" not in st.session_state:
    st.session_state.tema_claro = False
if "tentativas" not in st.session_state:
    st.session_state.tentativas = 0
if "bloqueado_ate" not in st.session_state:
    st.session_state.bloqueado_ate = 0.0

MAX_TENTATIVAS = 5
BLOQUEIO_SEGUNDOS = 60


def verificar_credenciais(usuario_digitado: str, senha_digitada: str) -> bool:
    usuarios = st.secrets.get("usuarios", {})
    senha_correta = usuarios.get(usuario_digitado)
    if not senha_correta:
        return False
    # Comparação em bytes: compare_digest com str só aceita ASCII.
    return hmac.compare_digest(
        str(senha_digitada).encode("utf-8"), str(senha_correta).encode("utf-8")
    )


def aplicar_estilo(claro: bool):
    if claro:
        T = dict(
            base="#f2f3f5", glow="rgba(255,255,255,.9)", txt="#0f1217", sub="#5b6270", label="#1b1f27",
            pill_b="rgba(0,0,0,.35)", pill_r="rgba(0,0,0,.14)", dot="#111111", linha="rgba(0,0,0,.30)",
            card="linear-gradient(180deg,#ffffff,#f4f5f7)", card_b="rgba(0,0,0,.14)", card_r="rgba(0,0,0,.05)",
            card_s="0 26px 50px rgba(15,18,23,.14)", in_bg="#f1f2f5", in_b="rgba(0,0,0,.14)",
            in_t="#0f1217", ph="#7b8290", ic="%237b8290", olho="#4b5260",
            btn="linear-gradient(90deg,#2a3346 0%,#46526b 55%,#2e374b 100%)", btn_b="rgba(0,0,0,.25)",
            th_bg="rgba(0,0,0,.03)", th_b="rgba(0,0,0,.16)", th_t="#4b5260",
        )
    else:
        T = dict(
            base="#000000", glow="rgba(40,48,62,.20)", txt="#e8eaed", sub="#9aa0aa", label="#e5e7eb",
            pill_b="rgba(255,255,255,.30)", pill_r="rgba(255,255,255,.10)", dot="#ffffff",
            linha="rgba(255,255,255,.28)",
            card="linear-gradient(180deg, rgba(22,24,29,.94), rgba(7,8,10,.96))",
            card_b="rgba(255,255,255,.16)", card_r="rgba(255,255,255,.07)",
            card_s="0 30px 60px rgba(0,0,0,.85)", in_bg="#0b0c0f", in_b="rgba(255,255,255,.12)",
            in_t="#e5e7eb", ph="#8a909b", ic="%239aa0aa", olho="#aab0ba",
            btn="linear-gradient(90deg,#46536c 0%,#6a7893 55%,#4b5973 100%)", btn_b="rgba(255,255,255,.22)",
            th_bg="rgba(255,255,255,.03)", th_b="rgba(255,255,255,.14)", th_t="#aeb4be",
        )

    aneis = tp.uri(tp.aneis(escuro=not claro))
    ic_user = tp.uri(tp.ICONE_USUARIO.format(c=T["ic"].replace("%23", "#")))
    ic_lock = tp.uri(tp.ICONE_CADEADO.format(c=T["ic"].replace("%23", "#")))

    st.markdown(
        f"""
        <style>
            #MainMenu, header, footer {{visibility: hidden;}}

            .stApp {{
                background:
                    radial-gradient(circle at 50% 50%, {T["glow"]} 0%, transparent 42%),
                    url("{aneis}") center center / cover no-repeat,
                    {T["base"]};
                color: {T["txt"]};
            }}

            /* coluna central: cartão com 333px */
            .block-container {{
                padding-top: max(3.2rem, calc(50vh - 205px));
                padding-bottom: 4rem;
                padding-left: 1rem;
                padding-right: 1rem;
                max-width: calc(333px + 2rem);
                margin: 0 auto;
            }}

            /* ---------- TOPO: barra + aba com o logo ---------- */
            .topo {{position: fixed; top: 0; left: 0; right: 0; height: 56px;
                    pointer-events: none; z-index: 9999;}}
            .topo-barra {{position: absolute; top: 0; left: 0; right: 0; height: 10px;}}
            .topo svg {{position: absolute; top: 0; left: 50%; transform: translateX(-50%);}}

            /* ---------- TÍTULO ---------- */
            .titulo-wrap {{position: relative; display: flex; justify-content: center; margin-bottom: 16px;}}
            .titulo-wrap::before, .titulo-wrap::after {{
                content: ""; position: absolute; top: 50%; width: 130px; height: 1px;
            }}
            .titulo-wrap::before {{right: calc(50% + 80px); background: linear-gradient(90deg, transparent, {T["linha"]});}}
            .titulo-wrap::after {{left: calc(50% + 80px); background: linear-gradient(270deg, transparent, {T["linha"]});}}
            .titulo-pill {{
                position: relative; padding: 7px 26px 7px 30px; border-radius: 999px;
                border: 1px solid {T["pill_b"]}; outline: 1px solid {T["pill_r"]}; outline-offset: 4px;
                font-size: 1.4rem; font-weight: 600; letter-spacing: .16em; color: {T["txt"]};
                line-height: 1.3;
            }}
            .titulo-pill::before, .titulo-pill::after {{
                content: ""; position: absolute; top: 50%; width: 5px; height: 5px; margin-top: -2.5px;
                border-radius: 50%; background: {T["dot"]}; box-shadow: 0 0 8px 1px {T["dot"]};
            }}
            .titulo-pill::before {{left: -13px;}}
            .titulo-pill::after {{right: -13px;}}
            .sub-title {{
                text-align: center; font-size: .82rem; line-height: 1.5; color: {T["sub"]};
                max-width: 270px; margin: 0 auto 22px auto;
            }}

            /* ---------- CARTÃO ---------- */
            [data-testid="stForm"] {{
                background: {T["card"]};
                border: 1px solid {T["card_b"]};
                border-radius: 22px;
                padding: 1.85rem 2.05rem 1.9rem 2.05rem;
                box-shadow: 0 0 0 5px {T["card_r"]}, {T["card_s"]};
                width: 100%;
            }}

            .stTextInput [data-testid="stWidgetLabel"] {{padding-bottom: 2px;}}
            .stTextInput label, .stTextInput label p {{
                color: {T["label"]} !important; font-size: .82rem !important; font-weight: 500 !important;
            }}
            .stTextInput [data-testid="stTextInputRootElement"],
            .stTextInput [data-baseweb="input"],
            .stTextInput [data-baseweb="base-input"],
            .stTextInput [data-baseweb="input"] > div,
            .stTextInput [data-baseweb="input"] button {{
                background-color: {T["in_bg"]} !important;
            }}
            .stTextInput [data-baseweb="input"] {{
                border: 1px solid {T["in_b"]} !important;
                border-radius: 999px !important;
                height: 34px;
            }}
            .stTextInput [data-baseweb="base-input"] {{border-radius: 999px !important;}}
            .stTextInput input {{
                background-color: {T["in_bg"]} !important;
                color: {T["in_t"]} !important;
                -webkit-text-fill-color: {T["in_t"]} !important;
                border: none !important;
                padding: 0 .85rem 0 2.5rem !important;
                font-size: .82rem !important;
                font-weight: 400 !important;
                background-repeat: no-repeat !important;
                background-position: 14px center !important;
            }}
            .st-key-login_usuario input {{background-image: url("{ic_user}") !important;}}
            .st-key-login_senha input {{background-image: url("{ic_lock}") !important;}}
            .stTextInput input::placeholder {{
                color: {T["ph"]} !important; -webkit-text-fill-color: {T["ph"]} !important;
                opacity: 1; font-weight: 400;
            }}
            .stTextInput [data-baseweb="input"]:focus-within {{
                border-color: {T["pill_b"]} !important; box-shadow: 0 0 0 3px {T["pill_r"]} !important;
            }}
            .stTextInput [data-baseweb="input"] button {{color: {T["olho"]} !important;}}

            /* ---------- BOTÃO ENTRAR (largura total) ---------- */
            .st-key-btn_entrar,
            [data-testid="stElementContainer"]:has(> [data-testid="stFormSubmitButton"]),
            [data-testid="stFormSubmitButton"],
            [data-testid="stFormSubmitButton"] > div {{
                width: 100% !important; max-width: 100% !important;
            }}
            [data-testid="stFormSubmitButton"] button {{
                width: 100% !important; min-height: 36px;
                background: {T["btn"]} !important;
                color: #ffffff !important;
                border: 1px solid {T["btn_b"]} !important;
                border-radius: 9px !important;
                font-weight: 600 !important; font-size: .85rem !important;
                margin-top: .7rem !important;
                box-shadow: inset 0 1px 0 rgba(255,255,255,.22), 0 8px 18px rgba(0,0,0,.35) !important;
            }}
            [data-testid="stFormSubmitButton"] button:hover {{filter: brightness(1.12);}}

            /* ---------- BOTÃO DE TEMA (pílula no rodapé) ---------- */
            .st-key-btn_alternar_tema {{
                position: fixed !important; bottom: 20px; left: 50%; transform: translateX(-50%);
                width: auto !important; z-index: 30;
            }}
            .st-key-btn_alternar_tema button {{
                min-height: 26px; height: 26px; width: auto !important; padding: 0 14px !important;
                font-size: .72rem !important; border-radius: 999px !important; gap: .4rem;
                background-color: {T["th_bg"]} !important; color: {T["th_t"]} !important;
                border: 1px solid {T["th_b"]} !important;
            }}
            .st-key-btn_alternar_tema button:hover {{border-color: {T["pill_b"]} !important;}}

            [data-testid="stAlert"] {{border-radius: 12px;}}
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(tp.logo_notch(escuro=not claro), unsafe_allow_html=True)


def _botao(funcao, rotulo, **extra):
    """Botão em largura total; tenta os parâmetros novos e recua se a versão não os tiver."""
    for kw in ({"width": "stretch"}, {}):
        try:
            return funcao(rotulo, **extra, **kw)
        except TypeError:
            continue
    return funcao(rotulo)


def tela_login():
    aplicar_estilo(st.session_state.tema_claro)

    st.markdown(
        '<div class="titulo-wrap"><div class="titulo-pill">PRICING</div></div>'
        '<div class="sub-title">Introduza as suas credenciais para aceder ao painel executivo</div>',
        unsafe_allow_html=True,
    )

    with st.form("login_form", clear_on_submit=False):
        usuario = st.text_input(
            "Utilizador",
            placeholder="Digite o seu utilizador",
            key="login_usuario",
        ).strip()
        senha = st.text_input(
            "Palavra-passe",
            type="password",
            placeholder="Digite a sua senha",
            key="login_senha",
        )
        entrar = _botao(st.form_submit_button, "Entrar", key="btn_entrar")

        if entrar:
            agora = time.time()
            if agora < st.session_state.bloqueado_ate:
                restante = int(st.session_state.bloqueado_ate - agora) + 1
                st.error(f"Muitas tentativas. Aguarde {restante}s e tente novamente.")
            elif verificar_credenciais(usuario, senha):
                st.session_state.logado = True
                st.session_state.usuario_atual = usuario
                st.session_state.tentativas = 0
                st.rerun()
            else:
                st.session_state.tentativas += 1
                if st.session_state.tentativas >= MAX_TENTATIVAS:
                    st.session_state.tentativas = 0
                    st.session_state.bloqueado_ate = agora + BLOQUEIO_SEGUNDOS
                st.error("Utilizador ou palavra-passe inválidos.")

    rotulo = "Tema Escuro" if st.session_state.tema_claro else "Tema Claro"
    try:
        clicou = st.button(rotulo, icon=":material/light_mode:", key="btn_alternar_tema")
    except TypeError:
        clicou = st.button(rotulo, key="btn_alternar_tema")
    if clicou:
        st.session_state.tema_claro = not st.session_state.tema_claro
        st.rerun()


def sair():
    st.session_state.logado = False
    st.session_state.usuario_atual = None
    st.session_state.pop("ultima_execucao", None)
    st.rerun()


if not st.session_state.logado:
    tela_login()
else:
    import painel

    painel.render(st.session_state.usuario_atual, sair)
